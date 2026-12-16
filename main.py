"""Entry point: scrape articles, convert to Markdown, save to disk."""
import logging
import sys

from optibot.cleaner import to_markdown
from optibot.config import OUTPUT_DIR
from optibot.scraper import fetch_articles

MIN_BODY_CHARS = 50  # below this, an article is treated as empty

log = logging.getLogger("optibot")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    scraped, empty = 0, []

    for article in fetch_articles():
        filename, markdown = to_markdown(article)
        (OUTPUT_DIR / filename).write_text(markdown, encoding="utf-8")
        scraped += 1

        # Body = everything after the first blank line (header ends there)
        body = markdown.split("\n\n", 1)[1]
        if len(body.strip()) < MIN_BODY_CHARS:
            empty.append(filename)

    for name in empty:
        log.warning("empty article: %s", name)
    log.info("scraped=%d written=%d empty=%d", scraped, scraped, len(empty))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        main()
    except Exception:
        log.exception("job failed")
        sys.exit(1)  # non-zero so the scheduler flags the run as failed
