"""The SPA fallback may only serve files inside the built frontend directory."""

import pytest
from fastapi.testclient import TestClient

from api import main


@pytest.fixture
def static_client(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>Application</html>", encoding="utf-8")
    (dist / "public.txt").write_text("Public build asset", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("Private synthetic sentinel", encoding="utf-8")
    (dist / "external-link.txt").symlink_to(outside)
    monkeypatch.setattr(main, "FRONTEND_DIST", dist)
    return TestClient(main.app)


@pytest.mark.parametrize("method", ["get", "head"])
@pytest.mark.parametrize("path", ["/..%2Foutside.txt", "/external-link.txt"])
def test_static_routes_reject_files_outside_the_build_directory(static_client, method, path):
    response = getattr(static_client, method)(path)
    assert response.status_code == 404
    assert "Private synthetic sentinel" not in response.text


def test_public_build_file_and_spa_navigation_still_work(static_client):
    assert static_client.get("/public.txt").text == "Public build asset"
    assert static_client.get("/review/nested-route").text == "<html>Application</html>"
    assert static_client.head("/review/nested-route").status_code == 200


def test_spa_fallback_cannot_follow_an_index_symlink_outside_the_build(static_client):
    index = main.FRONTEND_DIST / "index.html"
    index.unlink()
    index.symlink_to(main.FRONTEND_DIST.parent / "outside.txt")
    response = static_client.get("/review/nested-route")
    assert response.status_code == 404
    assert "Private synthetic sentinel" not in response.text
