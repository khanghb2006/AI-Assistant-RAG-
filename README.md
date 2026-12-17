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

- **Scrape:** Zendesk Help Center API (`en-us`, paginated, drafts skipped), 399 articles. HTML becomes clean Markdown (scripts, styles, iframes dropped) with front-matter and an `Article URL:` line.
- **Delta:** each article's SHA-256 hash is stored as metadata on its document in the Gemini store, so no database is needed and fresh containers are safe. New id = `added`, different hash = `updated`, same hash = `skipped`. Duplicate documents, and documents whose article is gone (deleted, draft, empty), are removed.
- **Chunking:** static, **512 tokens per chunk, 128 overlap** (512 is Gemini's max). Help articles are short step lists, so a chunk usually holds a whole section and the overlap avoids cutting a step in half.
- **Bot:** `chat.py` sends the required system prompt with the File Search tool (`gemini-3.5-flash-lite`) and prints up to 3 `Article URL:` lines from the retrieved sources.

## Daily job

GitHub Actions (`.github/workflows/daily.yml`) builds the Docker image and runs it daily at 02:00 UTC. The key comes from the `GEMINI_API_KEY` repository secret.

- **Latest run log:** https://github.com/khanghb2006/AI-Assistant-RAG-/actions/runs/49983219234
- **All runs:** https://github.com/khanghb2006/AI-Assistant-RAG-/actions/workflows/daily.yml

## Not done / known limits

- GitHub Actions instead of DigitalOcean/Render: free, and it still runs the Docker image.
- English articles only; images and video are kept as links.
- The bot does not hard-refuse off-topic questions; it answers from the nearest docs.
- No fine-tuning: the docs change often, and retrieval keeps answers tied to them.
