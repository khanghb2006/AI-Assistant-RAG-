"""Gemini File Search I/O. Article hashes live on the store itself (as document
metadata), so delta detection survives stateless cloud containers."""
import io
import time
from typing import NamedTuple

from google import genai
from google.genai import types

STORE_NAME = "optibot-docs"
INDEX_TIMEOUT = 120  # seconds to wait for one document to be indexed

# Chunking: 512 tokens per chunk (Gemini's max), 128 overlap (25%)
CHUNK_SIZE, CHUNK_OVERLAP = 512, 128
CHUNKING = types.ChunkingConfig(
    white_space_config=types.WhiteSpaceConfig(
        max_tokens_per_chunk=CHUNK_SIZE, max_overlap_tokens=CHUNK_OVERLAP
    )
)


class RemoteFile(NamedTuple):
    hash: str
    doc_name: str


def get_or_create_store(client: genai.Client) -> str:
    """Return the name of the file search store called STORE_NAME, creating it if missing."""
    for store in client.file_search_stores.list():  # auto-paginates
        if store.display_name == STORE_NAME:
            return store.name
    created = client.file_search_stores.create(config={"display_name": STORE_NAME})
    return created.name


def index_documents(docs) -> tuple[dict[int, RemoteFile], list[str]]:
    """Split documents into ({article_id: RemoteFile}, names of stale documents).
    Stale = missing/old-format tags, or an extra copy of an article already seen."""
    state, stale = {}, []
    for doc in docs:
        meta = {m.key: m.string_value for m in doc.custom_metadata or []}
        if not (meta.get("article_id") and meta.get("hash")):
            stale.append(doc.name)
            continue
        article_id = int(meta["article_id"])
        if article_id in state:
            stale.append(doc.name)
        else:
            state[article_id] = RemoteFile(meta["hash"], doc.name)
    return state, stale


def get_remote_state(client: genai.Client, store_name: str):
    """Read what is already uploaded; see index_documents for the return value."""
    return index_documents(client.file_search_stores.documents.list(parent=store_name))


def upload_article(
    client: genai.Client, store_name: str, filename: str, markdown: str, article_id: int, hash: str
) -> str:
    """Upload one article tagged with id + hash, wait until indexed. Returns document name."""
    op = client.file_search_stores.upload_to_file_search_store(
        file=io.BytesIO(markdown.encode("utf-8")),
        file_search_store_name=store_name,
        config=types.UploadToFileSearchStoreConfig(
            display_name=filename,
            mime_type="text/markdown",
            chunking_config=CHUNKING,
            custom_metadata=[
                # string, not numeric: numeric_value is a low-precision float and rounds big ids
                types.CustomMetadata(key="article_id", string_value=str(article_id)),
                types.CustomMetadata(key="hash", string_value=hash),
            ],
        ),
    )
    deadline = time.time() + INDEX_TIMEOUT
    while not op.done:  # indexing runs in the background
        if time.time() > deadline:
            raise TimeoutError(f"Indexing {filename} took over {INDEX_TIMEOUT}s")
        time.sleep(2)
        op = client.operations.get(op)
    if op.error:
        raise RuntimeError(f"Indexing failed for {filename}: {op.error}")
    return op.response.document_name


def delete_document(client: genai.Client, doc_name: str) -> None:
    """Remove a document (and its chunks) from the store."""
    client.file_search_stores.documents.delete(name=doc_name, config={"force": True})


def estimate_chunks(markdown: str) -> int:
    """Rough chunk count; the API does not report it. ~4 chars per token."""
    tokens = len(markdown) // 4
    step = CHUNK_SIZE - CHUNK_OVERLAP
    return max(1, -(-(tokens - CHUNK_OVERLAP) // step))  # ceil division
