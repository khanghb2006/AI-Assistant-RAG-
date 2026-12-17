"""Entry point: scrape -> Markdown -> detect delta -> upload to Gemini File Search."""
import logging
import sys
import time

from google import genai
from google.genai import types

from optibot.cleaner import to_markdown
from optibot.config import GEMINI_API_KEY, OUTPUT_DIR
from optibot.delta import compute_delta, content_hash
from optibot.scraper import fetch_articles
from optibot.uploader import (
    delete_document,
    estimate_chunks,
    get_or_create_store,
    get_remote_state,
    upload_article,
)

MIN_BODY_CHARS = 50  # below this, an article is treated as empty

log = logging.getLogger("optibot")


def scrape() -> tuple[dict[int, tuple[str, str]], list[str]]:
    """Save every article to disk. Returns ({id: (filename, markdown)}, empty filenames)."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    articles, empty = {}, []
    for article in fetch_articles():
        filename, markdown = to_markdown(article)
        (OUTPUT_DIR / filename).write_text(markdown, encoding="utf-8")

        # Body = everything after the first blank line (header ends there)
        if len(markdown.split("\n\n", 1)[1].strip()) < MIN_BODY_CHARS:
            empty.append(filename)  # saved for inspection, but never uploaded
        else:
            articles[article["id"]] = (filename, markdown)
    return articles, empty


def main() -> None:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set (see .env.sample)")
    start = time.time()

    articles, empty = scrape()
    for name in empty:
        log.warning("empty article: %s", name)

    # 60s cap per HTTP call so a stalled connection fails instead of hanging forever
    client = genai.Client(api_key=GEMINI_API_KEY, http_options=types.HttpOptions(timeout=60_000))
    store = get_or_create_store(client)
    remote, stale = get_remote_state(client, store)

    # Self-heal: remove duplicates and documents tagged in an old, unreadable format
    for doc_name in stale:
        delete_document(client, doc_name)

    local_hashes = {i: content_hash(md) for i, (_, md) in articles.items()}
    delta = compute_delta(local_hashes, {i: r.hash for i, r in remote.items()})

    # Articles gone from the source (deleted, unpublished, draft, now empty) must leave the store too
    gone = [remote[i].doc_name for i in remote.keys() - articles.keys()]
    for doc_name in gone:
        delete_document(client, doc_name)

    # Any failure aborts with exit 1; a rerun resumes because finished uploads are skipped.
    chunks = 0
    todo = delta.added + delta.updated
    for n, article_id in enumerate(todo, 1):
        filename, markdown = articles[article_id]
        log.info("uploading %d/%d: %s", n, len(todo), filename)
        upload_article(client, store, filename, markdown, article_id, local_hashes[article_id])
        if article_id in remote:  # updated: drop the old version only after the new one is in
            delete_document(client, remote[article_id].doc_name)
        chunks += estimate_chunks(markdown)

    log.info(
        "scraped=%d added=%d updated=%d skipped=%d empty=%d removed=%d chunks_est=%d duration=%ds",
        len(articles) + len(empty), len(delta.added), len(delta.updated),
        len(delta.skipped), len(empty), len(stale) + len(gone), chunks, time.time() - start,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        main()
    except Exception:
        log.exception("job failed")
        sys.exit(1)  # non-zero so the scheduler flags the run as failed
