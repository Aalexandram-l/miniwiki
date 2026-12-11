from tests.conftest import make_page


def test_search_by_title_and_by_text(editor_client):
    make_page(editor_client, "/a", "Python guide", "nothing here")
    make_page(editor_client, "/b", "Other", "all about python decorators")
    make_page(editor_client, "/c", "Unrelated", "cats")
    results = editor_client.get("/api/search", params={"q": "python"}).json()
    assert [r["path"] for r in results] == ["/a", "/b"]  # заголовок раньше текста
    assert "python" in results[1]["snippet"].lower()


def test_search_is_case_insensitive_for_cyrillic(editor_client):
    make_page(editor_client, "/ru", "Привет мир", "Обработка Естественного Языка")
    assert len(editor_client.get("/api/search", params={"q": "привет"}).json()) == 1
    assert len(editor_client.get("/api/search", params={"q": "ЕСТЕСТВЕННОГО"}).json()) == 1


def test_search_special_chars_are_literal(editor_client):
    make_page(editor_client, "/p", "100% done", "a_b")
    make_page(editor_client, "/q", "other", "axb")
    assert [r["path"] for r in editor_client.get("/api/search", params={"q": "a_b"}).json()] == ["/p"]
    assert [r["path"] for r in editor_client.get("/api/search", params={"q": "100%"}).json()] == ["/p"]


def test_empty_query_returns_nothing(editor_client):
    make_page(editor_client, "/a")
    assert editor_client.get("/api/search", params={"q": ""}).json() == []


def test_tags_filter_and_listing(editor_client):
    make_page(editor_client, "/a", tags=["nlp", "ml"])
    make_page(editor_client, "/b", tags=["nlp"])
    make_page(editor_client, "/c", tags=[])
    assert [p["path"] for p in editor_client.get("/api/pages", params={"tag": "nlp"}).json()] == ["/a", "/b"]
    assert editor_client.get("/api/tags").json() == [
        {"tag": "ml", "count": 1}, {"tag": "nlp", "count": 2}
    ]
    by_tag = editor_client.get("/api/search", params={"tag": "ml"}).json()
    assert [r["path"] for r in by_tag] == ["/a"]


def test_tree_is_nested_by_path(editor_client):
    make_page(editor_client, "/docs", "Docs")
    make_page(editor_client, "/docs/nlp", "NLP")
    make_page(editor_client, "/x/y/z", "Deep")
    tree = editor_client.get("/api/tree").json()
    docs = next(n for n in tree if n["name"] == "docs")
    assert docs["exists"] is True
    assert docs["children"][0]["path"] == "/docs/nlp"
    x = next(n for n in tree if n["name"] == "x")
    assert x["exists"] is False  # промежуточный узел без страницы
    assert x["children"][0]["children"][0]["path"] == "/x/y/z"
