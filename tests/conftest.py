import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

ADMIN = ("admin", "admin-pass-123")
USER_PASSWORD = "password-123"


@pytest.fixture
def app(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "test.db"),
        secret_key="test-secret-key-0123456789",
        admin_username=ADMIN[0],
        admin_password=ADMIN[1],
    )
    return create_app(settings)


def _login(app, username, password):
    client = TestClient(app)
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return client


def _user_client(app, admin_client, username, role):
    response = admin_client.post(
        "/api/users", json={"username": username, "password": USER_PASSWORD, "role": role}
    )
    assert response.status_code == 201, response.text
    return _login(app, username, USER_PASSWORD)


@pytest.fixture
def anon_client(app):
    return TestClient(app)


@pytest.fixture
def admin_client(app):
    return _login(app, *ADMIN)


@pytest.fixture
def editor_client(app, admin_client):
    return _user_client(app, admin_client, "editor1", "editor")


@pytest.fixture
def reader_client(app, admin_client):
    return _user_client(app, admin_client, "reader1", "reader")


def make_page(client, path, title="Title", content="text", tags=None):
    response = client.post(
        "/api/pages", json={"path": path, "title": title, "content": content, "tags": tags or []}
    )
    assert response.status_code == 201, response.text
    return response.json()
