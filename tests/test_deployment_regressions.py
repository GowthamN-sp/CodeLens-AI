from collections import OrderedDict
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

import backend.main as main
from backend.api import evaluation, health
from backend.services import embeddings, ingestion
from backend.services.demo_seeding import SAMPLE_DIRECTORY
from backend.services.evaluation import load_cases
from backend.services.vector_store import PgVectorStore


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "_request_windows", OrderedDict())
    return TestClient(main.app)


@pytest.mark.parametrize("demo, expected", [(True, 403), (False, 200)])
def test_evaluation_execution_is_local_only(monkeypatch, client, demo, expected):
    run = Mock(return_value={"total_cases": 4})
    monkeypatch.setattr(evaluation, "DEMO_MODE", demo)
    monkeypatch.setattr(evaluation, "run_evaluation", run)
    assert client.post("/api/evaluation/run").status_code == expected
    assert run.call_count == (0 if demo else 1)


def test_evaluation_sources_are_seeded_engineering_documents():
    cases = load_cases()
    assert cases
    for case in cases:
        assert case["doc_type"] == "engineering"
        assert case["expected_sources"]
        for source in case["expected_sources"]:
            assert (SAMPLE_DIRECTORY / source).is_file()


def test_health_database_failure_returns_unavailable(monkeypatch, client):
    monkeypatch.setattr(health, "get_collection", Mock(side_effect=RuntimeError("private database error")))
    response = client.get("/api/health")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database is not ready."}


def test_huggingface_uses_provider_route_and_validates_vectors(monkeypatch):
    monkeypatch.setattr(embeddings, "EMBEDDING_PROVIDER", "huggingface")
    monkeypatch.setattr(embeddings, "HF_API_TOKEN", "test-token")
    monkeypatch.setattr(embeddings, "EMBEDDING_MODEL_NAME", "org/model")
    monkeypatch.setattr(embeddings, "EMBEDDING_DIMENSION", 3)
    post = Mock(return_value=SimpleNamespace(status_code=200, json=lambda: [[0.1, 0.2, 0.3]]))
    monkeypatch.setattr(embeddings.httpx, "post", post)
    assert embeddings.embed_texts(["question"]) == [[0.1, 0.2, 0.3]]
    assert post.call_args.args[0] == (
        "https://router.huggingface.co/hf-inference/models/org/model/pipeline/feature-extraction"
    )
    assert post.call_args.kwargs["json"] == {"inputs": ["question"]}
    post.return_value.json = lambda: [[0.1]]
    with pytest.raises(RuntimeError, match="dimension mismatch"):
        embeddings.embed_texts(["question"])


@pytest.mark.parametrize("provider", ["pgvector", "chroma"])
def test_ingestion_keeps_text_out_of_chunk_metadata(monkeypatch, provider):
    store = Mock()
    store.get.return_value = {"ids": ["old"], "metadatas": [{}]}
    store.count.return_value = 2
    monkeypatch.setattr(ingestion, "VECTOR_STORE", provider)
    monkeypatch.setattr(ingestion, "get_collection", lambda: store)
    monkeypatch.setattr(ingestion, "chunk_text", lambda text: ["first", "second"])
    monkeypatch.setattr(ingestion, "embed_texts", lambda chunks: [[0.1], [0.2]])
    ingestion.index_document_text("sample.txt", "complete document", "engineering", 17)
    write = store.replace_document if provider == "pgvector" else store.add
    metadata = write.call_args.kwargs["metadatas"]
    assert all("extracted_text" not in item for item in metadata)
    assert all(item["source"] == "sample.txt" and item["chunk_index"] == i for i, item in enumerate(metadata))
    if provider == "pgvector":
        store.delete.assert_not_called()
        assert write.call_args.kwargs["extracted_text"] == "complete document"
    else:
        store.delete.assert_called_once_with(ids=["old"])


class TransactionConnection:
    """Small transactional double: committed state changes only on normal exit."""

    def __init__(self, fail_chunk=None):
        self.state = {"document": ("old text",), "chunks": ["old chunk"]}
        self.calls = []
        self.fail_chunk = fail_chunk
        self.insertions = 0
        self.exits = []

    def __enter__(self):
        self.pending = deepcopy(self.state)
        return self

    def __exit__(self, exc_type, *args):
        self.exits.append(exc_type)
        if exc_type is None:
            self.state = self.pending

    def cursor(self):
        return self.Cursor(self)

    class Cursor:
        def __init__(self, conn):
            self.conn = conn

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def execute(self, sql, params=()):
            conn = self.conn
            conn.calls.append((sql, params))
            if sql.lstrip().startswith("INSERT INTO codelens_chunks_documents"):
                conn.pending["document"] = params
            elif sql.startswith("DELETE FROM codelens_chunks "):
                conn.pending["chunks"] = []
            elif sql.lstrip().startswith("INSERT INTO codelens_chunks\n"):
                conn.insertions += 1
                if conn.insertions == conn.fail_chunk:
                    raise RuntimeError("injected insertion failure")
                conn.pending["chunks"].append(params)


@pytest.mark.parametrize("fail_chunk", [None, 1, 2])
def test_postgres_replacement_commits_or_preserves_old_document(monkeypatch, fail_chunk):
    conn = TransactionConnection(fail_chunk)
    old = deepcopy(conn.state)
    store = PgVectorStore.__new__(PgVectorStore)
    store.table, store.dimension = "codelens_chunks", 1
    connect = Mock(return_value=conn)
    monkeypatch.setattr(store, "_connect", connect)
    metadata = [{"source": "sample.txt", "chunk_index": i, "extracted_text": "legacy copy"} for i in range(2)]

    def replace():
        store.replace_document(
            ids=["new-0", "new-1"], documents=["first", "second"],
            metadatas=metadata, embeddings=[[0.1], [0.2]], source="sample.txt",
            doc_type="engineering", document_hash="new-hash", extracted_text="new text", size_bytes=8,
        )

    if fail_chunk:
        with pytest.raises(RuntimeError, match="injected"):
            replace()
        assert conn.state == old
        assert conn.exits == [RuntimeError]
    else:
        replace()
        assert conn.state["document"][4] == "new text"
        assert len(conn.state["chunks"]) == 2
        assert all("extracted_text" not in row[6] for row in conn.state["chunks"])
    connect.assert_called_once()
    assert sum("INSERT INTO codelens_chunks_documents" in sql for sql, _ in conn.calls) == 1


@pytest.mark.parametrize("fail", [False, True])
def test_seed_lock_is_transaction_scoped_and_released_on_exit(monkeypatch, fail):
    conn = TransactionConnection()
    store = PgVectorStore.__new__(PgVectorStore)
    monkeypatch.setattr(store, "_connect", lambda: conn)
    try:
        with store.demo_seed_lock():
            assert not conn.exits
            if fail:
                raise RuntimeError("seed failure")
    except RuntimeError:
        assert fail
    assert conn.exits == [RuntimeError if fail else None]
    assert len(conn.calls) == 1
    assert "pg_advisory_xact_lock" in conn.calls[0][0]


def test_rate_limits_expire_and_preserve_active_client_limits(monkeypatch):
    monkeypatch.setattr(main, "_request_windows", OrderedDict())
    monkeypatch.setattr(main, "MAX_RATE_LIMIT_CLIENTS", 2)
    monkeypatch.setattr(main, "MAX_REQUESTS_PER_MINUTE", 2)
    allow = main.allow_rate_limited_request
    assert allow("a", 0)
    assert allow("b", 1)
    assert allow("a", 2)
    assert not allow("c", 3)  # Full: don't evict an active client's limit.
    assert not allow("a", 3)
    assert len(main._request_windows) == 2
    assert allow("c", 61)  # b expired; a still has its request at t=2.
    assert list(main._request_windows) == ["a", "c"]
    assert allow("d", 122)
    assert list(main._request_windows) == ["d"]
