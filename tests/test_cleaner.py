from optibot.cleaner import to_markdown


def article(body, title="How to Add a Video", id=123):
    return {
        "id": id,
        "title": title,
        "html_url": f"https://support.optisigns.com/hc/en-us/articles/{id}-x",
        "updated_at": "2026-01-01T00:00:00Z",
        "body": body,
    }


def convert(body):
    return to_markdown(article(body))[1]


def test_headings_become_markdown():
    assert "## Steps" in convert("<h2>Steps</h2><p>Do this.</p>")


def test_relative_links_are_kept():
    md = convert('<p>See <a href="/hc/en-us/articles/1">the guide</a>.</p>')
    assert "[the guide](/hc/en-us/articles/1)" in md


def test_code_block_is_fenced():
    assert "```" in convert("<pre>npm install</pre>")


def test_noise_is_removed():
    md = convert("<script>alert(1)</script><style>p{}</style><iframe src='x'></iframe><p>Real text</p>")
    assert "Real text" in md
    assert "alert" not in md and "p{}" not in md and "iframe" not in md


def test_nbsp_becomes_plain_space():
    assert "\xa0" not in convert("<p>a&nbsp;b</p>")


def test_file_has_front_matter_and_article_url():
    filename, md = to_markdown(article("<p>Body text here.</p>"))
    url = "https://support.optisigns.com/hc/en-us/articles/123-x"
    assert filename == "123-how-to-add-a-video.md"
    assert md.startswith("---\nid: 123\n")
    assert f"# How to Add a Video\nArticle URL: {url}" in md
