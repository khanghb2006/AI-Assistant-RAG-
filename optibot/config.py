"""Central settings: env vars and constants."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # read .env if present (Docker passes real env vars instead)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
VECTOR_STORE_ID = os.getenv("VECTOR_STORE_ID", "")

ARTICLES_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json"
PER_PAGE = 100  # Zendesk maximum
OUTPUT_DIR = Path("data/articles")
