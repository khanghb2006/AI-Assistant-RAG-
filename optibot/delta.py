"""Decide which articles are new, changed, or unchanged (pure logic, no I/O)."""
import hashlib
from typing import NamedTuple


class Delta(NamedTuple):
    added: list[int]
    updated: list[int]
    skipped: list[int]


def content_hash(markdown: str) -> str:
    """Fingerprint of an article's Markdown; changes whenever the text changes."""
    return hashlib.sha256(markdown.encode("utf-8")).hexdigest()


def compute_delta(local: dict[int, str], remote: dict[int, str]) -> Delta:
    """Compare {article_id: hash} from this run (local) with the last run (remote)."""
    added, updated, skipped = [], [], []
    for article_id, new_hash in local.items():
        if article_id not in remote:
            added.append(article_id)
        elif remote[article_id] != new_hash:
            updated.append(article_id)
        else:
            skipped.append(article_id)
    return Delta(added, updated, skipped)
