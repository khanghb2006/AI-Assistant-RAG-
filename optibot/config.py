"""Central settings: env vars and constants."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # read .env if present (Docker passes real env vars instead)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

ARTICLES_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json"
PER_PAGE = 100  # Zendesk maximum
OUTPUT_DIR = Path("data/articles")
