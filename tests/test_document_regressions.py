import asyncio
import threading
from collections import OrderedDict
from copy import deepcopy
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import UploadFile
from fastapi.testclient import TestClient

import backend.main as main
from backend.api import documents as api
from backend.services import documents, ingestion
from backend.utils.filenames import safe_filename, validate_source


class ChromaDouble:
    """Model partial writes so preservation checks assert stored data."""

    def __init__(self, fail_add=False):
        self.records = {
            "old": ("old text", {
                "source": "guide.md", "doc_type": "engineering",
                "document_hash": ingestion.content_hash("old text"),
            }),
        }
        self.fail_add = fail_add
        self.old_present_during_add = False

    def get(self, **kwargs):
        return {
            "ids": list(self.records),
            "metadatas": [meta for _, meta in self.records.values()],
        }

    def count(self):
        return len(self.records)

    def add(self, *, ids, documents, metadatas, embeddings):
        self.old_present_during_add = "old" in self.records
        for index, (chunk_id, text, meta) in enumerate(zip(ids, documents, metadatas)):
            self.records[chunk_id] = (text, meta)
            if self.fail_add and index == 0:
                raise RuntimeError("injected partial insertion failure")

    def delete(self, *, ids):
        for chunk_id in ids:
            self.records.pop(chunk_id, None)


@pytest.fixture
def chroma(monkeypatch):
    store = ChromaDouble()
    monkeypatch.setattr(ingestion, "VECTOR_STORE", "chroma")
    monkeypatch.setattr(ingestion, "get_collection", lambda: store)
    monkeypatch.setattr(ingestion, "chunk_text", lambda text: [text + " first", text + " second"])
    monkeypatch.setattr(ingestion, "embed_texts", lambda chunks: [[0.1] for _ in chunks])
    return store


@pytest.mark.parametrize("text,force", [("new text", False), ("old text", True)])
def test_partial_chroma_insert_preserves_previous_chunks(chroma, text, force):
    chroma.fail_add = True
    previous = deepcopy(chroma.records)
    with pytest.raises(RuntimeError, match="partial insertion"):
        ingestion.index_document_text("guide.md", text, "engineering", force=force)
    assert chroma.old_present_during_add
    assert chroma.records == previous


@pytest.mark.parametrize("text,force", [("new text", False), ("old text", True)])
def test_chroma_replacement_removes_old_generation_only_after_insert(chroma, text, force):
    result = ingestion.index_document_text("guide.md", text, "engineering", force=force)
    assert chroma.old_present_during_add
    assert "old" not in chroma.records
    assert result["new_chunks"] == len(chroma.records) == 2
    assert all(record[0].startswith(text) for record in chroma.records.values())


def test_identical_text_with_changed_category_updates_index(chroma):
    result = ingestion.index_document_text("guide.md", "old text", "other")
    assert not result.get("duplicate")
    assert all(meta["doc_type"] == "other" for _, meta in chroma.records.values())


def test_failed_old_generation_deletion_cleans_up_new_chunks(chroma, monkeypatch):
    previous = deepcopy(chroma.records)
    delete = chroma.delete

    def fail_old_deletion(*, ids):
        if ids == ["old"]:
            raise RuntimeError("injected deletion failure")
        delete(ids=ids)

    monkeypatch.setattr(chroma, "delete", fail_old_deletion)
    with pytest.raises(RuntimeError, match="deletion failure"):
        ingestion.index_document_text("guide.md", "new text", "engineering")
    assert chroma.records == previous


def test_forced_postgres_reindex_bypasses_duplicate_detection(monkeypatch):
    store = Mock()
    store.get.return_value = {
        "ids": ["old"],
        "metadatas": [{"document_hash": ingestion.content_hash("same text"), "doc_type": "engineering"}],
    }
    store.count.return_value = 1
    monkeypatch.setattr(ingestion, "VECTOR_STORE", "pgvector")
    monkeypatch.setattr(ingestion, "get_collection", lambda: store)
    embed = Mock(return_value=[[0.1]])
    monkeypatch.setattr(ingestion, "embed_texts", embed)
    result = ingestion.index_document_text("guide.md", "same text", "engineering", force=True)
    embed.assert_called_once()
    store.replace_document.assert_called_once()
    store.delete.assert_not_called()
    assert result["new_chunks"] == 1


@pytest.mark.parametrize("filename", ["NUL.txt", "con.md", "COM1.pdf", "aux.backup.txt", "LPT9.txt", "..", "a" * 241 + ".txt"])
def test_invalid_upload_names_are_rejected(filename):
    with pytest.raises(ValueError):
        safe_filename(filename)


@pytest.mark.parametrize("filename", ["../guide.md", r"C:\fakepath\guide.md", r"..\guide.md"])
def test_upload_name_normalization_is_platform_independent(filename):
    assert safe_filename(filename) == "guide.md"
    with pytest.raises(ValueError):
        validate_source(filename)


def test_binary_content_after_first_four_kilobytes_is_rejected():
    with pytest.raises(ValueError, match="binary"):
        documents.upload_and_index("guide.md", b"a" * 5000 + b"\x00", "engineering")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "_request_windows", OrderedDict())
    monkeypatch.setattr(api, "DEMO_MODE", False)
    monkeypatch.setattr(api, "DEMO_UPLOADS_ENABLED", True)
    return TestClient(main.app)


@pytest.mark.parametrize("name,status", [("guide.md", 200), ("new.md", 429)])
def test_document_limit_allows_replacements(client, monkeypatch, name, status):
    monkeypatch.setattr(api, "MAX_DOCUMENTS_PER_OWNER", 1)
    monkeypatch.setattr(api, "list_documents", lambda: [{"source": "guide.md"}])
    index = Mock(return_value={"source": name, "new_chunks": 1, "total_chunks": 1})
    monkeypatch.setattr(api, "upload_and_index", index)
    response = client.post("/api/documents/upload", files={"file": (name, b"text")})
    assert response.status_code == status
    assert index.call_count == (1 if status == 200 else 0)


@pytest.mark.parametrize("method,suffix", [("get", "/preview"), ("delete", ""), ("post", "/reindex")])
def test_document_routes_reject_path_aliases(client, monkeypatch, method, suffix):
    storage = Mock(side_effect=AssertionError("Invalid source reached storage"))
    monkeypatch.setattr(api, "list_documents", storage)
    monkeypatch.setattr(api, "delete_document", storage)
    response = getattr(client, method)("/api/documents/..%5Cguide.md" + suffix)
    assert response.status_code == 400
    storage.assert_not_called()


@pytest.mark.parametrize("provider", ["chroma", "pgvector"])
def test_reindex_route_rebuilds_unchanged_documents(client, monkeypatch, tmp_path, provider):
    monkeypatch.setattr(api, "VECTOR_STORE", provider)
    monkeypatch.setattr(api, "DATA_DIR", tmp_path)
    (tmp_path / "guide.md").write_text("same text", encoding="utf-8")
    monkeypatch.setattr(api, "list_documents", lambda: [{"source": "guide.md", "doc_type": "engineering"}])
    monkeypatch.setattr(api, "get_collection", lambda: SimpleNamespace(get_document_text=lambda source: ("same text", 9)))
    index = Mock(return_value={"source": "guide.md", "new_chunks": 1, "total_chunks": 1})
    monkeypatch.setattr(api, "index_document", index)
    monkeypatch.setattr(api, "index_document_text", index)
    assert client.post("/api/documents/guide.md/reindex").status_code == 200
    assert index.call_args.kwargs == {"force": True}


@pytest.mark.parametrize("fail", [False, True])
def test_upload_indexing_runs_off_event_loop_and_closes_file(monkeypatch, fail):
    event_thread = threading.get_ident()
    worker_threads = []
    monkeypatch.setattr(api, "DEMO_MODE", False)
    monkeypatch.setattr(api, "DEMO_UPLOADS_ENABLED", True)
    monkeypatch.setattr(api, "list_documents", lambda: [])

    def index(*args):
        worker_threads.append(threading.get_ident())
        if fail:
            raise RuntimeError("private provider failure")
        return {"source": "guide.md", "new_chunks": 1, "total_chunks": 1}

    monkeypatch.setattr(api, "upload_and_index", index)
    file = UploadFile(file=BytesIO(b"text"), filename="guide.md")
    if fail:
        with pytest.raises(api.HTTPException) as exc:
            asyncio.run(api.upload_document(file, "engineering"))
        assert exc.value.status_code == 500
        assert "private provider failure" not in exc.value.detail
    else:
        asyncio.run(api.upload_document(file, "engineering"))
    assert worker_threads and worker_threads[0] != event_thread
    assert file.file.closed


def test_postgres_deletion_never_removes_local_file(monkeypatch, tmp_path):
    path = tmp_path / "guide.md"
    path.write_text("local copy", encoding="utf-8")
    store = Mock()
    store.get.return_value = {"ids": ["old"]}
    monkeypatch.setattr(ingestion, "VECTOR_STORE", "pgvector")
    monkeypatch.setattr(ingestion, "DATA_DIR", tmp_path)
    monkeypatch.setattr(ingestion, "get_collection", lambda: store)
    assert ingestion.delete_document("guide.md")
    assert path.read_text(encoding="utf-8") == "local copy"
    store.delete.assert_called_once_with(ids=["old"], where={"source": "guide.md"})


def test_unindexed_local_file_deletion_reports_success(monkeypatch, tmp_path):
    path = tmp_path / "guide.md"
    path.write_text("not indexed", encoding="utf-8")
    monkeypatch.setattr(ingestion, "VECTOR_STORE", "chroma")
    monkeypatch.setattr(ingestion, "DATA_DIR", tmp_path)
    monkeypatch.setattr(ingestion, "get_collection", lambda: SimpleNamespace(get=lambda **kwargs: {"ids": []}))
    assert ingestion.delete_document("guide.md")
    assert not path.exists()


def test_document_listing_uses_one_metadata_read_and_handles_legacy_nulls(monkeypatch, tmp_path):
    path = tmp_path / "not-indexed.md"
    path.write_text("not indexed", encoding="utf-8")
    store = Mock()
    store.count.return_value = 2
    store.get.return_value = {"metadatas": [None, {"source": "guide.md", "doc_type": "engineering"}]}
    monkeypatch.setattr(documents, "VECTOR_STORE", "chroma")
    monkeypatch.setattr(documents, "get_collection", lambda: store)
    monkeypatch.setattr(documents, "list_data_files", lambda: [path])
    result = {item["source"]: item for item in documents.list_documents()}
    assert result["guide.md"]["chunks"] == 1
    assert result["not-indexed.md"]["chunks"] == 0
    store.get.assert_called_once_with(include=["metadatas"])


def test_real_chroma_upload_reindex_and_partial_failure(monkeypatch, tmp_path):
    chromadb = pytest.importorskip("chromadb")
    from chromadb.config import Settings

    client = chromadb.PersistentClient(
        path=str(tmp_path / "chroma"), settings=Settings(anonymized_telemetry=False),
    )
    collection = client.create_collection("document-regression", embedding_function=None)
    data_dir = tmp_path / "documents"
    for module in (documents, ingestion):
        monkeypatch.setattr(module, "DATA_DIR", data_dir)
        monkeypatch.setattr(module, "VECTOR_STORE", "chroma")
        monkeypatch.setattr(module, "get_collection", lambda: collection)
    embed = Mock(side_effect=lambda chunks: [[1.0, 0.0, 0.0] for _ in chunks])
    monkeypatch.setattr(ingestion, "embed_texts", embed)

    documents.upload_and_index("guide.md", b"original text", "engineering")
    original_ids = collection.get()["ids"]
    assert documents.upload_and_index("guide.md", b"original text", "engineering")["duplicate"]
    assert embed.call_count == 1

    ingestion.index_document(data_dir / "guide.md", "engineering", force=True)
    assert collection.count() == 1
    assert collection.get()["ids"] != original_ids
    assert embed.call_count == 2

    documents.upload_and_index("guide.md", b"original text", "other")
    previous = collection.get(include=["documents", "metadatas"])
    assert previous["metadatas"][0]["doc_type"] == "other"
    real_add = type(collection).add

    def partial_add(self, *, ids, documents, metadatas, embeddings):
        real_add(self, ids=ids[:1], documents=documents[:1], metadatas=metadatas[:1], embeddings=embeddings[:1])
        raise RuntimeError("injected real-store insertion failure")

    monkeypatch.setattr(type(collection), "add", partial_add)
    with pytest.raises(RuntimeError, match="real-store insertion failure"):
        documents.upload_and_index("guide.md", b"replacement text", "other")
    assert collection.get(include=["documents", "metadatas"]) == previous
    assert (data_dir / "guide.md").read_bytes() == b"original text"
    assert sorted(path.name for path in data_dir.iterdir()) == ["guide.md"]
