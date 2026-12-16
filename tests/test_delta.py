from optibot.delta import compute_delta, content_hash


def test_hash_changes_with_content():
    assert content_hash("a") == content_hash("a")
    assert content_hash("a") != content_hash("b")


def test_compute_delta_splits_added_updated_skipped():
    local = {1: "h1", 2: "h2-new", 3: "h3"}
    remote = {2: "h2-old", 3: "h3"}
    delta = compute_delta(local, remote)
    assert delta.added == [1]
    assert delta.updated == [2]
    assert delta.skipped == [3]


def test_second_run_uploads_nothing():
    state = {1: "h1", 2: "h2"}
    delta = compute_delta(state, state)  # idempotent: same input, no work
    assert delta.added == [] and delta.updated == []
