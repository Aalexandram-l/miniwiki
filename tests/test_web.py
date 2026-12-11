from tests.conftest import make_page


def test_anonymous_is_redirected_to_login(anon_client):
    response = anon_client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_web_login_flow(anon_client):
    assert anon_client.get("/login").status_code == 200
    bad = anon_client.post("/login", data={"username": "admin", "password": "nope-nope"})
    assert bad.status_code == 401
    ok = anon_client.post(
        "/login", data={"username": "admin", "password": "admin-pass-123"}, follow_redirects=False
    )
    assert ok.status_code == 303
    assert anon_client.get("/").status_code == 200


def test_create_view_edit_delete_via_web(admin_client):
    created = admin_client.post(
        "/_/new",
        data={"path": "/docs/web", "title": "Web page", "tags": "public, demo", "content": "# Hi"},
        follow_redirects=False,
    )
    assert created.status_code == 303
    assert created.headers["location"] == "/docs/web"

    view = admin_client.get("/docs/web")
    assert view.status_code == 200
    assert "<h1>Hi</h1>" in view.text
    assert "#demo" in view.text

    edited = admin_client.post(
        "/_/edit/docs/web", data={"title": "Web 2", "tags": "demo", "content": "changed"}, follow_redirects=False
    )
    assert edited.status_code == 303
    assert "Web 2" in admin_client.get("/docs/web").text

    deleted = admin_client.post("/_/delete/docs/web", follow_redirects=False)
    assert deleted.status_code == 303
    assert admin_client.get("/docs/web").status_code == 404


def test_web_form_validation_error_keeps_input(admin_client):
    response = admin_client.post("/_/new", data={"path": "/bad path", "title": "T", "content": "keep me"})
    assert response.status_code == 422
    assert "keep me" in response.text


def test_xss_in_web_view_and_title(admin_client):
    make_page(admin_client, "/xss", "<b>bold</b> title", "<script>alert(1)</script>")
    page = admin_client.get("/xss").text
    assert "<script>alert(1)</script>" not in page
    assert "<b>bold</b> title" not in page  # заголовок экранирован


def test_preview_is_sanitized(admin_client):
    response = admin_client.post("/_/preview", data={"content": "**x** <script>alert(1)</script>"})
    assert response.status_code == 200
    assert "<strong>x</strong>" in response.text
    assert "<script>" not in response.text


def test_reader_web_permissions(admin_client, reader_client):
    make_page(admin_client, "/pub", "Pub", "x", ["public"])
    make_page(admin_client, "/priv", "Priv", "x", [])
    assert reader_client.get("/pub").status_code == 200
    assert reader_client.get("/priv").status_code == 403
    assert reader_client.get("/_/new").status_code == 403
    assert reader_client.get("/_/export").status_code == 403
    sidebar = reader_client.get("/").text
    assert 'href="/pub"' in sidebar
    assert 'href="/priv"' not in sidebar


def test_web_export_admin_only(admin_client, editor_client):
    assert admin_client.get("/_/export").status_code == 200
    assert editor_client.get("/_/export").status_code == 403


def test_web_search_and_unknown_page(admin_client):
    make_page(admin_client, "/s", "Searchable", "needle in text")
    assert "Searchable" in admin_client.get("/_/search", params={"q": "needle"}).text
    assert admin_client.get("/no/such/page").status_code == 404
    assert admin_client.get("/favicon.ico").status_code == 404
