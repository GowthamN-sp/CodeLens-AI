from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.api import chat as chat_api
from backend.main import app
from backend.services import demo_seeding, embeddings
from backend.services.vector_store import PgVectorStore


client = TestClient(app)


@pytest.mark.parametrize(
    ("method", "url", "kwargs"),
    [
        ("post", "/api/documents/upload", {"files": {"file": ("sample.txt", b"sample")}}),
        ("delete", "/api/documents/sample.txt", {}),
        ("post", "/api/documents/sample.txt/reindex", {}),
    ],
)
def test_public_demo_document_mutations_are_disabled(monkeypatch, method, url, kwargs):
    monkeypatch.setattr("backend.api.documents.DEMO_UPLOADS_ENABLED", False)
    response = getattr(client, method)(url, **kwargs)
    assert response.status_code == 403
    assert "read-only" in response.json()["detail"]


def test_seed_demo_documents_is_persistent_and_idempotent(monkeypatch):
    class SeedStore:
        def __init__(self):
            self.seeded = {}

        @contextmanager
        def demo_seed_lock(self):
            yield

        def demo_seed_is_current(self, source, digest):
            return self.seeded.get(source) == digest

        def mark_demo_seeded(self, source, digest):
            self.seeded[source] = digest

    store = SeedStore()
    indexed = []
    monkeypatch.setattr(demo_seeding, "VECTOR_STORE", "pgvector")
    monkeypatch.setattr(demo_seeding, "OWNER_ID", "public-demo")
    monkeypatch.setattr(demo_seeding, "get_collection", lambda: store)

    def index(source, text, doc_type, size):
        indexed.append(source)
        return {"source": source, "new_chunks": 1}

    monkeypatch.setattr(demo_seeding, "index_document_text", index)
    first = demo_seeding.seed_demo_documents()
    second = demo_seeding.seed_demo_documents()

    assert len(first) == len(list(demo_seeding.SAMPLE_DIRECTORY.glob("*.txt")))
    assert all(result["status"] == "seeded" for result in first)
    assert all(result["status"] == "already_seeded" for result in second)
    assert len(indexed) == len(first)


def test_seed_rejects_non_demo_owner(monkeypatch):
    monkeypatch.setattr(demo_seeding, "VECTOR_STORE", "pgvector")
    monkeypatch.setattr(demo_seeding, "OWNER_ID", "another-owner")
    with pytest.raises(RuntimeError, match="DEMO_OWNER_ID=public-demo"):
        demo_seeding.seed_demo_documents()


def test_embedding_response_validates_batch_and_dimension(monkeypatch):
    monkeypatch.setattr(embeddings, "EMBEDDING_DIMENSION", 3)
    assert embeddings._validate_vectors([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]], 2) == [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]
    with pytest.raises(RuntimeError, match="dimension mismatch"):
        embeddings._validate_vectors([[0.1, 0.2]], 1)
    with pytest.raises(RuntimeError, match="batch size"):
        embeddings._validate_vectors([[0.1, 0.2, 0.3]], 2)
    with pytest.raises(RuntimeError, match="non-finite"):
        embeddings._validate_vectors([[0.1, float("nan"), 0.3]], 1)


def test_embedding_response_accepts_single_vector_and_pools_token_output(monkeypatch):
    monkeypatch.setattr(embeddings, "EMBEDDING_DIMENSION", 2)
    assert embeddings._validate_vectors([0.2, 0.4], 1) == [[0.2, 0.4]]
    pooled = embeddings._validate_vectors([[[0.0, 1.0], [1.0, 0.0]]], 1, allow_token_vectors=True)
    assert pooled == [[0.5, 0.5]]


def test_fastembed_provider_is_lazy_batched_and_shape_checked(monkeypatch):
    class FakeTextEmbedding:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def embed(self, texts):
            return iter([[0.1, 0.2, 0.3] for _ in texts])

    monkeypatch.setattr(embeddings, "EMBEDDING_PROVIDER", "fastembed")
    monkeypatch.setattr(embeddings, "EMBEDDING_DIMENSION", 3)
    monkeypatch.setattr(embeddings, "_fastembed_model", None)
    monkeypatch.setattr(embeddings, "FASTEMBED_THREADS", 1)
    monkeypatch.setattr(embeddings, "EMBEDDING_MODEL_NAME", "test-model")
    monkeypatch.setattr(embeddings, "FASTEMBED_CACHE_DIR", "test-cache")
    monkeypatch.setitem(__import__("sys").modules, "fastembed", type("Module", (), {"TextEmbedding": FakeTextEmbedding}))

    result = embeddings.embed_texts(["first", "second"])
    assert len(result) == 2
    assert result[0] == [0.1, 0.2, 0.3]
    assert embeddings._fastembed_model.kwargs == {
        "model_name": "test-model",
        "cache_dir": "test-cache",
        "threads": 1,
    }


def test_pgvector_queries_always_scope_to_current_owner(monkeypatch):
    class Cursor:
        def __init__(self, connection):
            self.connection = connection

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query, params=()):
            self.connection.calls.append((query, params))

        def fetchone(self):
            return (1,)

        def fetchall(self):
            query = self.connection.calls[-1][0]
            if "SELECT id, source" in query:
                return [("id", "sample.txt", "engineering", 0, "evidence", {"source": "sample.txt"})]
            return [("evidence", {"source": "sample.txt"}, 0.1)]

    class Connection:
        def __init__(self):
            self.calls = []

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def cursor(self):
            return Cursor(self)

    store = PgVectorStore.__new__(PgVectorStore)
    store.table = "codelens_chunks"
    conn = Connection()
    monkeypatch.setattr(store, "_connect", lambda: conn)
    monkeypatch.setattr("backend.services.vector_store.OWNER_ID", "public-demo")

    assert store.count() == 1
    assert "owner_id = %s" in conn.calls[0][0]
    assert conn.calls[0][1] == ("public-demo",)

    store.query([[0.1, 0.2]], 3, where={"doc_type": "engineering"})
    query, params = conn.calls[1]
    assert "owner_id = %s" in query
    assert params[1:3] == ["public-demo", "engineering"]

    store.get(where={"source": "sample.txt"})
    assert "owner_id = %s" in conn.calls[2][0]
    assert conn.calls[2][1][:2] == ["public-demo", "sample.txt"]


def test_daily_quota_sql_is_atomic_and_owner_scoped(monkeypatch):
    class Cursor:
        def __init__(self, connection):
            self.connection = connection

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query, params=()):
            self.connection.calls.append((query, params))

        def fetchone(self):
            return None

    class Connection:
        def __init__(self):
            self.calls = []

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def cursor(self):
            return Cursor(self)

    store = PgVectorStore.__new__(PgVectorStore)
    store.table = "codelens_chunks"
    conn = Connection()
    monkeypatch.setattr(store, "_connect", lambda: conn)
    monkeypatch.setattr("backend.services.vector_store.OWNER_ID", "public-demo")

    assert store.consume_demo_request(50) is False
    query, params = conn.calls[0]
    assert "ON CONFLICT" in query and "RETURNING request_count" in query
    assert "timezone('UTC', now())::date" in query
    assert params == ("public-demo", 50)

def test_persistent_daily_quota_exhaustion_is_user_friendly(monkeypatch):
    class Store:
        def consume_demo_request(self, limit):
            return False

    monkeypatch.setattr(chat_api, "DEMO_MODE", True)
    monkeypatch.setattr(chat_api, "VECTOR_STORE", "pgvector")
    monkeypatch.setattr(chat_api, "get_collection", lambda: Store())

    response = client.post("/api/chat/stream", json={"question": "Explain the system", "doc_type": "all"})
    assert response.status_code == 429
    assert "limit has been reached" in response.json()["detail"]


def test_streaming_provider_failure_is_reported_as_stream_error(monkeypatch):
    class Collection:
        def count(self):
            return 1

    def fail_stream(question, chunks):
        yield {"type": "sources", "sources": []}
        raise chat_api.GroqRequestError("Groq rate limit reached. Please retry shortly.")

    monkeypatch.setattr(chat_api, "DEMO_MODE", False)
    monkeypatch.setattr(chat_api, "get_collection", lambda: Collection())
    monkeypatch.setattr(chat_api, "query_documents", lambda *args: [{"text": "source", "source": "sample.txt"}])
    monkeypatch.setattr(chat_api, "stream_answer", fail_stream)

    response = client.post("/api/chat/stream", json={"question": "What happened?", "doc_type": "all"})
    events = [__import__("json").loads(line) for line in response.text.splitlines()]
    assert response.status_code == 200
    assert events[-1] == {"type": "error", "message": "Groq rate limit reached. Please retry shortly."}


def test_render_production_configuration_has_supported_python_and_sample_seed():
    root = Path(__file__).resolve().parents[1]
    render = (root / "render.yaml").read_text(encoding="utf-8")
    production_requirements = (root / "requirements-prod.txt").read_text(encoding="utf-8").lower()

    assert "PYTHON_VERSION" in render and "3.11.11" in render
    assert "python -m backend.seed_demo &&" in render
    assert "openai/gpt-oss-20b" in render
    assert "DEMO_UPLOADS_ENABLED" in render and 'value: "false"' in render
    assert "fastembed>=0.9.1,<1" in production_requirements
    assert "sentence-transformers" not in production_requirements
    assert "torch" not in production_requirements
