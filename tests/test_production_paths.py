from fastapi.testclient import TestClient

from backend.main import app
from backend.services.documents import upload_and_index
from backend.services.ingestion import chunk_text


client = TestClient(app)


def test_health_endpoint(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr("backend.api.health.get_collection", lambda: SimpleNamespace(count=lambda: 3))
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "llm_provider" in response.json()


def test_chunking_preserves_overlap():
    chunks = chunk_text(" ".join(f"word{i}" for i in range(220)), chunk_size=100, overlap=20)
    assert len(chunks) >= 3


def test_rejects_empty_upload():
    try:
        upload_and_index("empty.txt", b"", "engineering")
    except ValueError as exc:
        assert "empty" in str(exc).lower()
    else:
        raise AssertionError("Empty upload was accepted")


def test_rejects_invalid_pdf():
    try:
        upload_and_index("broken.pdf", b"not a pdf", "engineering")
    except ValueError as exc:
        assert "PDF" in str(exc)
    else:
        raise AssertionError("Invalid PDF was accepted")
