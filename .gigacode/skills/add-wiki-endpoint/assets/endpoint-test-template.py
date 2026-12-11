"""Шаблон теста нового эндпоинта. Скопируй в tests/, замени ENDPOINT и данные.

Фикстуры anon_client, reader_client, editor_client, admin_client определены в tests/conftest.py.
"""
ENDPOINT = "/api/REPLACE_ME"


def test_requires_login(anon_client):
    r = anon_client.get(ENDPOINT)
    assert r.status_code == 401


def test_forbidden_for_reader(reader_client):
    r = reader_client.get(ENDPOINT)
    assert r.status_code == 403  # убери, если метод доступен reader


def test_success_for_editor(editor_client):
    r = editor_client.get(ENDPOINT)
    assert r.status_code == 200


def test_validation_error(editor_client):
    r = editor_client.post(ENDPOINT, json={})
    assert r.status_code == 422
