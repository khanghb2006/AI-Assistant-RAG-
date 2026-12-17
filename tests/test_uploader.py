from types import SimpleNamespace as NS

from optibot.uploader import index_documents


def doc(name, article_id=None, hash=None):
    tags = []
    if article_id is not None:
        tags.append(NS(key="article_id", string_value=article_id))
    if hash is not None:
        tags.append(NS(key="hash", string_value=hash))
    return NS(name=name, custom_metadata=tags)


def test_big_ids_survive_round_trip():
    state, stale = index_documents([doc("d1", "360016252394", "h")])
    assert 360016252394 in state and stale == []  # no precision loss


def test_duplicates_and_untagged_docs_are_stale():
    docs = [doc("d1", "1", "h"), doc("d2", "1", "h"), doc("d3"), doc("d4", "2", "h2")]
    state, stale = index_documents(docs)
    assert set(state) == {1, 2}
    assert stale == ["d2", "d3"]
