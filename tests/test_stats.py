"""Тесты для GET /api/stats."""
from tests.conftest import make_page


def test_stats_empty_wiki(admin_client):
    """Статистика пустой вики: 0 страниц, 0 тегированных, >=1 пользователь."""
    resp = admin_client.get("/api/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["pages"] == 0
    assert data["tagged"] == 0
    assert data["users"] >= 1


def test_stats_counts_after_pages(editor_client):
    """Статистика отражает созданные страницы и теги."""
    make_page(editor_client, "/a", "A", "x", ["public"])
    make_page(editor_client, "/b", "B", "y", [])
    make_page(editor_client, "/c", "C", "z", ["tag1", "tag2"])

    resp = editor_client.get("/api/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert data["pages"] == 3
    assert data["tagged"] == 2  # /a и /c имеют теги; /b — нет
    assert data["users"] >= 2  # admin + editor


def test_stats_requires_login(anon_client):
    """Анонимный пользователь получает 401."""
    assert anon_client.get("/api/stats").status_code == 401


def test_stats_editor_allowed(admin_client, editor_client):
    """Роль editor может получать статистику."""
    resp = editor_client.get("/api/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "pages" in data
    assert "tagged" in data
    assert "users" in data


def test_stats_reader_denied(admin_client, reader_client):
    """Роль reader не может получать статистику (require_writer = admin+editor)."""
    assert reader_client.get("/api/stats").status_code == 403
