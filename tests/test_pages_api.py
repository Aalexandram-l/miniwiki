import pytest

from tests.conftest import make_page


def test_crud_flow(editor_client):
    created = make_page(editor_client, "/docs/nlp", "NLP", "# Hello", ["ml", "nlp"])
    assert created["path"] == "/docs/nlp"
    assert created["tags"] == ["ml", "nlp"]
    assert "<h1>Hello</h1>" in created["html"]

    got = editor_client.get("/api/pages/docs/nlp")
    assert got.status_code == 200
    assert got.json()["title"] == "NLP"

    updated = editor_client.put("/api/pages/docs/nlp", json={"title": "NLP 2", "tags": ["nlp"]})
    assert updated.status_code == 200
    assert updated.json()["title"] == "NLP 2"
    assert updated.json()["tags"] == ["nlp"]
    assert updated.json()["content"] == "# Hello"  # не переданное поле не меняется

    assert editor_client.delete("/api/pages/docs/nlp").status_code == 204
    assert editor_client.get("/api/pages/docs/nlp").status_code == 404


def test_path_is_normalized(editor_client):
    page = make_page(editor_client, "Docs/NLP/")
    assert page["path"] == "/docs/nlp"


def test_duplicate_path_conflict(editor_client):
    make_page(editor_client, "/a")
    response = editor_client.post("/api/pages", json={"path": "/a", "title": "x"})
    assert response.status_code == 409


@pytest.mark.parametrize("bad", ["/a b", "/../etc/passwd", "/api/x", "/_/new", "/", "/a//b", "/страница"])
def test_invalid_paths_rejected(editor_client, bad):
    response = editor_client.post("/api/pages", json={"path": bad, "title": "x"})
    assert response.status_code == 422


def test_invalid_title_and_tags_rejected(editor_client):
    assert editor_client.post("/api/pages", json={"path": "/a", "title": "   "}).status_code == 422
    bad_tag = {"path": "/a", "title": "t", "tags": ["bad tag!"]}
    assert editor_client.post("/api/pages", json=bad_tag).status_code == 422


def test_update_and_delete_missing_page(editor_client):
    assert editor_client.put("/api/pages/nope", json={"title": "x"}).status_code == 404
    assert editor_client.delete("/api/pages/nope").status_code == 404


def test_xss_script_is_not_returned_as_tag(editor_client):
    make_page(editor_client, "/xss", "XSS", "<script>alert(1)</script>")
    body = editor_client.get("/api/pages/xss").json()
    assert "<script" not in body["html"].lower()
    assert body["content"] == "<script>alert(1)</script>"  # исходник хранится как есть


def test_sql_injection_in_path_is_harmless(editor_client):
    make_page(editor_client, "/safe")
    assert editor_client.get("/api/pages/safe' OR '1'='1").status_code == 422
    assert editor_client.get("/api/pages/safe").status_code == 200
