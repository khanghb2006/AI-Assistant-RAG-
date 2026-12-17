"""Ask OptiBot a question: python chat.py "How do I add a YouTube video?" """
import sys

from google import genai
from google.genai import types

from optibot.config import GEMINI_API_KEY
from optibot.uploader import get_or_create_store

MODEL = "gemini-3.5-flash-lite"
ARTICLE_URL = "https://support.optisigns.com/hc/en-us/articles"

# Required by the assignment: keep verbatim. Gemini has no saved assistant,
# so this is sent with every request.
SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def ask(question: str) -> None:
    if not GEMINI_API_KEY:
        raise SystemExit("GEMINI_API_KEY is not set (see .env.sample)")
    client = genai.Client(api_key=GEMINI_API_KEY, http_options=types.HttpOptions(timeout=60_000))
    store = get_or_create_store(client)
    response = client.models.generate_content(
        model=MODEL,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,  # low = stick to the docs
            tools=[types.Tool(file_search=types.FileSearch(file_search_store_names=[store]))],
        ),
    )
    print(response.text)

    # Print citations ourselves so every reply shows plain "Article URL:" lines.
    # File names start with the article id, and Zendesk resolves /articles/<id>.
    # Blocked or ungrounded answers have no candidates/metadata
    meta = response.candidates[0].grounding_metadata if response.candidates else None
    chunks = meta.grounding_chunks if meta and meta.grounding_chunks else []
    titles = {c.retrieved_context.title for c in chunks if c.retrieved_context}
    print()
    for title in sorted(titles)[:3]:  # system prompt: max 3 citations
        print(f"Article URL: {ARTICLE_URL}/{title.split('-')[0]}")


if __name__ == "__main__":
    ask(" ".join(sys.argv[1:]) or "How do I add a YouTube video?")
