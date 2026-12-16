"""Turn a Zendesk article (HTML) into clean Markdown."""
import json
import re

from bs4 import BeautifulSoup
from markdownify import markdownify


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80]


def _html_to_md(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup(["script", "style", "iframe"]):  # noise, not content
        tag.decompose()
    md = markdownify(str(soup), heading_style="ATX")  # "# Title" style headings
    md = md.replace("\xa0", " ")  # non-breaking space
    return re.sub(r"\n{3,}", "\n\n", md).strip()  # collapse blank lines


def to_markdown(article: dict) -> tuple[str, str]:
    """Return (filename, markdown). Relative links are kept as-is."""
    title, url = article["title"].strip(), article["html_url"]
    front_matter = (
        "---\n"
        f"id: {article['id']}\n"
        f"title: {json.dumps(title)}\n"  # json quoting keeps YAML valid
        f"url: {url}\n"
        f"updated_at: {article['updated_at']}\n"
        "---\n"
    )
    body = f"# {title}\nArticle URL: {url}\n\n{_html_to_md(article['body'])}\n"
    return f"{article['id']}-{_slug(title)}.md", front_matter + body
