import io
import zipfile

from tests.conftest import make_page


def test_export_structure_matches_paths(admin_client):
    make_page(admin_client, "/docs", "Docs", "root page")
    make_page(admin_client, "/docs/nlp", "NLP \"quoted\"", "# NLP\n\ntext", ["public", "ml"])
    make_page(admin_client, "/a/b/c", "Deep", "deep")

    response = admin_client.get("/api/export")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert "attachment" in response.headers["content-disposition"]

    archive = zipfile.ZipFile(io.BytesIO(response.content))
    assert sorted(archive.namelist()) == ["a/b/c.md", "docs.md", "docs/nlp.md"]

    nlp = archive.read("docs/nlp.md").decode("utf-8")
    assert nlp.startswith('---\ntitle: "NLP \\"quoted\\""\ntags: [ml, public]\n---\n\n')
    assert nlp.endswith("# NLP\n\ntext")


def test_export_only_for_admin(anon_client, editor_client, reader_client):
    assert anon_client.get("/api/export").status_code == 401
    assert editor_client.get("/api/export").status_code == 403
    assert reader_client.get("/api/export").status_code == 403


def test_export_empty_wiki(admin_client):
    archive = zipfile.ZipFile(io.BytesIO(admin_client.get("/api/export").content))
    assert archive.namelist() == []
