"""Тесты веб-интерфейса управления пользователями."""


def test_users_page_admin_200(admin_client):
    response = admin_client.get("/_/users")
    assert response.status_code == 200
    assert "Пользователи" in response.text


def test_users_page_editor_403(editor_client):
    response = editor_client.get("/_/users")
    assert response.status_code == 403


def test_users_page_reader_403(reader_client):
    response = reader_client.get("/_/users")
    assert response.status_code == 403


def test_create_user_success(admin_client):
    response = admin_client.post(
        "/_/users",
        data={"username": "newuser", "password": "password-123", "role": "reader"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/_/users"
    api_resp = admin_client.get("/api/users")
    usernames = [u["username"] for u in api_resp.json()]
    assert "newuser" in usernames


def test_create_user_duplicate(admin_client):
    response = admin_client.post(
        "/_/users",
        data={"username": "admin", "password": "password-123", "role": "reader"},
    )
    assert response.status_code == 409


def test_create_user_empty_username(admin_client):
    response = admin_client.post(
        "/_/users",
        data={"username": "", "password": "password-123", "role": "reader"},
    )
    assert response.status_code == 422


def test_create_user_short_password(admin_client):
    response = admin_client.post(
        "/_/users",
        data={"username": "newuser", "password": "short", "role": "reader"},
    )
    assert response.status_code == 422


def test_delete_user_success(admin_client):
    admin_client.post("/api/users", json={"username": "todelete", "password": "password-123", "role": "reader"})
    response = admin_client.post("/_/users/todelete/delete", follow_redirects=False)
    assert response.status_code == 303
    api_resp = admin_client.get("/api/users")
    usernames = [u["username"] for u in api_resp.json()]
    assert "todelete" not in usernames


def test_delete_nonexistent_user(admin_client):
    response = admin_client.post("/_/users/nonexistent/delete")
    assert response.status_code == 404


def test_users_link_visible_only_to_admin(admin_client, editor_client, reader_client):
    assert 'href="/_/users"' in admin_client.get("/").text
    assert 'href="/_/users"' not in editor_client.get("/").text
    assert 'href="/_/users"' not in reader_client.get("/").text
