"""Fetch all published articles from the Zendesk Help Center API."""
import time
from typing import Iterator

import requests

from optibot.config import ARTICLES_URL, PER_PAGE


def _get(url: str, params: dict | None = None, retries: int = 4) -> dict:
    """GET json, retrying with backoff on rate limit (429) or server errors."""
    for attempt in range(retries):
        resp = requests.get(url, params=params, timeout=30)
        if resp.status_code == 429 or resp.status_code >= 500:
            time.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
        return resp.json()
    raise RuntimeError(f"Giving up on {url} after {retries} tries")


def fetch_articles() -> Iterator[dict]:
    """Yield every non-draft article, following Zendesk pagination."""
    url, params = ARTICLES_URL, {"per_page": PER_PAGE}
    while url:
        data = _get(url, params)
        for article in data["articles"]:
            if not article["draft"]:
                yield article
        url, params = data.get("next_page"), None  # next_page already has the query
