from pathlib import Path
from fastapi.testclient import TestClient

from app.config import settings
from app.main import create_app


def test_health_ok_with_missing_optional_api_key(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "test_radar.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    monkeypatch.setattr(settings, "openalex_api_key", None)

    client = TestClient(create_app())
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db_ok"] is True
    assert isinstance(body["embeddings_available"], bool)
    assert body["openalex_key_configured"] is False
    assert body["version"] == settings.app_version
    assert "openalex_api_key" not in body


def test_health_reports_configured_key_as_boolean_only(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "test_radar.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    monkeypatch.setattr(settings, "openalex_api_key", "dummy-secret-value")

    client = TestClient(create_app())
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["openalex_key_configured"] is True
    assert "dummy-secret-value" not in response.text


def test_docs_endpoint_accessible() -> None:
    client = TestClient(create_app())
    response = client.get("/docs")
    assert response.status_code == 200
    assert "Swagger UI" in response.text
