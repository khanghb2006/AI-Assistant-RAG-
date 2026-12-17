# OptiBot mini-clone

A support bot that answers from the OptiSigns help center. A daily job scrapes the articles, converts them to clean Markdown, and uploads only new or changed ones to a **Gemini File Search** store.

![OptiBot answering "How do I add a YouTube video?"](assets/evidence.png)

## Setup

```bash
pip install -r requirements.txt
cp .env.sample .env        # then put your key in GEMINI_API_KEY
```

## Run locally

```bash
python main.py                                # scrape -> diff -> upload (exit 0 on success)
python chat.py "How do I add a YouTube video?"  # ask the bot
python -m pytest -q                           # 11 unit tests (cleaner, delta, uploader), no network or key needed

docker build -t optibot .
docker run --rm --env-file .env optibot       # same job, in Docker
```

## How it works

- **Scrape:** Zendesk Help Center API (`en-us`, paginated, drafts skipped), 399 articles. HTML becomes Markdown with headings, code blocks and relative links kept; scripts, styles and iframes dropped. Each file starts with front-matter and an `Article URL:` line (`data/articles/<id>-<slug>.md`).
- **Delta:** each article's SHA-256 hash is stored as metadata on its document in the Gemini store, so no database or local state is needed and the job is safe on a fresh container. Per run: new id = `added`, different hash = `updated` (new version uploaded, then old one deleted), same hash = `skipped`. Duplicate or untagged documents are removed.
- **Chunking:** static, **512 tokens per chunk with 128 overlap** (25%). 512 is Gemini's maximum. Help articles are short step lists, so a chunk usually holds a whole section and the overlap avoids cutting a step in half. The API does not report chunk counts, so the log shows an estimate (`chars / 4`).
- **Bot:** `chat.py` sends the required system prompt verbatim with the File Search tool (`gemini-3.5-flash-lite`). Gemini has no stored assistant, so the prompt travels with each request. Up to 3 `Article URL:` lines are printed from the sources actually retrieved.

## Daily job

GitHub Actions (`.github/workflows/daily.yml`) builds the Docker image and runs it once a day at 02:00 UTC. The key comes from the `GEMINI_API_KEY` repository secret.

- **Latest run log:** https://github.com/khanghb2006/AI-Assistant-RAG-/actions/runs/49983219234
- **All runs:** https://github.com/khanghb2006/AI-Assistant-RAG-/actions/workflows/daily.yml
- First run: `scraped=399 added=399 updated=0 skipped=0 empty=0 removed=496`
- Repeat run: `scraped=399 added=0 updated=0 skipped=399 empty=0 removed=0 duration=37s`

## Not done / known limits

- GitHub Actions instead of DigitalOcean/Render: free, and it still runs the Docker image.
- English articles only. Images and video are kept as links, not understood.
- Articles deleted from Zendesk are not yet removed from the store.
- The bot does not hard-refuse off-topic questions; it answers from the nearest docs.
- No fine-tuning: the docs change often, and retrieval keeps answers tied to them.
- Chunk counts are estimated. No retry/backoff on the Gemini side beyond the SDK defaults.
- No frontend (not required).
