import sqlite3

from tests.conftest import make_page


def test_anonymous_gets_401(anon_client):
    assert anon_client.get("/api/pages").status_code == 401
    assert anon_client.get("/api/auth/me").status_code == 401
    assert anon_client.post("/api/pages", json={"path": "/a", "title": "t"}).status_code == 401


def test_login_wrong_password_and_logout(app, anon_client):
    bad = anon_client.post("/api/auth/login", json={"username": "admin", "password": "wrong-pass"})
    assert bad.status_code == 401
    unknown = anon_client.post("/api/auth/login", json={"username": "nobody", "password": "wrong-pass"})
    assert unknown.json() == bad.json()  # одинаковое сообщение
    ok = anon_client.post("/api/auth/login", json={"username": "admin", "password": "admin-pass-123"})
    assert ok.status_code == 200 and ok.json()["role"] == "admin"
    assert anon_client.get("/api/auth/me").status_code == 200
    assert anon_client.post("/api/auth/logout").status_code == 204
    assert anon_client.get("/api/auth/me").status_code == 401


def test_admin_created_on_startup_and_password_hashed(app):
    path = app.state.settings.database_path
    row = sqlite3.connect(path).execute("SELECT role, password_hash FROM users WHERE username='admin'").fetchone()
    assert row[0] == "admin"
    assert row[1].startswith("$argon2")
    assert "admin-pass-123" not in row[1]


def test_bootstrap_is_idempotent(app):
    from app.main import create_app
    create_app(app.state.settings)  # второй старт не падает и не дублирует admin
    count = sqlite3.connect(app.state.settings.database_path).execute("SELECT COUNT(*) FROM users").fetchone()[0]
    assert count == 1


def test_reader_sees_only_public(admin_client, reader_client):
    make_page(admin_client, "/pub", "Public page", "hello", ["public"])
    make_page(admin_client, "/priv", "Private page", "hello secret", ["internal"])

    assert reader_client.get("/api/pages/pub").status_code == 200
    assert reader_client.get("/api/pages/priv").status_code == 403
    assert reader_client.get("/api/pages/missing").status_code == 404

    assert [p["path"] for p in reader_client.get("/api/pages").json()] == ["/pub"]
    assert [r["path"] for r in reader_client.get("/api/search", params={"q": "hello"}).json()] == ["/pub"]
    assert reader_client.get("/api/search", params={"q": "secret"}).json() == []
    assert [n["path"] for n in reader_client.get("/api/tree").json()] == ["/pub"]
    assert reader_client.get("/api/tags").json() == [{"tag": "public", "count": 1}]


def test_reader_cannot_write_export_or_manage_users(reader_client):
    assert reader_client.post("/api/pages", json={"path": "/n", "title": "t"}).status_code == 403
    assert reader_client.put("/api/pages/n", json={"title": "t"}).status_code == 403
    assert reader_client.delete("/api/pages/n").status_code == 403
    assert reader_client.post("/api/render", json={"markdown": "x"}).status_code == 403
    assert reader_client.get("/api/export").status_code == 403
    assert reader_client.get("/api/users").status_code == 403


def test_editor_reads_all_writes_but_not_export_or_users(admin_client, editor_client):
    make_page(admin_client, "/priv", "Private", "x", [])
    assert editor_client.get("/api/pages/priv").status_code == 200
    assert editor_client.post("/api/pages", json={"path": "/e", "title": "t"}).status_code == 201
    assert editor_client.put("/api/pages/e", json={"title": "t2"}).status_code == 200
    assert editor_client.delete("/api/pages/e").status_code == 204
    assert editor_client.get("/api/export").status_code == 403
    assert editor_client.post(
        "/api/users", json={"username": "hacker", "password": "password-123", "role": "admin"}
    ).status_code == 403


def test_admin_can_manage_users_and_export(admin_client):
    assert admin_client.get("/api/export").status_code == 200
    created = admin_client.post(
        "/api/users", json={"username": "newuser", "password": "password-123", "role": "reader"}
    )
    assert created.status_code == 201
    assert "password_hash" not in created.json()
    listing = admin_client.get("/api/users").json()
    assert all("password_hash" not in u for u in listing)


def test_user_validation_and_conflict(admin_client):
    ok = {"username": "dupe", "password": "password-123", "role": "reader"}
    assert admin_client.post("/api/users", json=ok).status_code == 201
    assert admin_client.post("/api/users", json=ok).status_code == 409
    assert admin_client.post("/api/users", json={**ok, "username": "x", "password": "short"}).status_code == 422
    assert admin_client.post("/api/users", json={**ok, "username": "role1", "role": "root"}).status_code == 422
