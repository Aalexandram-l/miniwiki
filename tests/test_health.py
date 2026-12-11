def test_health(anon_client):
    response = anon_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_docs_moved_from_docs_path(anon_client):
    assert anon_client.get("/api/openapi.json").status_code == 200
