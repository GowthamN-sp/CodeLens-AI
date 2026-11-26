from pathlib import Path

from backend.config import DATA_DIR, MAX_UPLOAD_MB, SUPPORTED_EXTENSIONS, VECTOR_STORE
from backend.services.ingestion import count_chunks_for_source, delete_document, index_document, list_data_files
from backend.services.vector_store import get_collection
import re
import tempfile


def classify_filename(filename: str) -> str:
    lower = filename.lower()
    if any(marker in lower for marker in ("resume", "cv", "curriculum")):
        return "resume"
    return "engineering"


def upload_and_index(filename: str, content: bytes, doc_type: str) -> dict:
    safe_name = re.sub(r'[<>:"/\\\\|?*\x00-\x1f]', "_", Path(filename).name).strip(". ")
    if not safe_name:
        raise ValueError("A safe filename could not be created.")
    suffix = Path(safe_name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("Only PDF and TXT files are supported.")
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError(f"File is too large. Maximum size is {MAX_UPLOAD_MB} MB.")
    if not content:
        raise ValueError("The uploaded file is empty.")
    if suffix == ".pdf" and not content.startswith(b"%PDF-"):
        raise ValueError("The uploaded PDF content is invalid.")
    if suffix == ".txt":
        if b"\x00" in content[:4096]:
            raise ValueError("The uploaded TXT file appears to be binary.")
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("The uploaded TXT file must be UTF-8 encoded.")

    if VECTOR_STORE == "pgvector":
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir) / safe_name
            temp_path.write_bytes(content)
            return index_document(temp_path, doc_type)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / safe_name
    path.write_bytes(content)
    try:
        return index_document(path, doc_type)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def list_documents() -> list[dict]:
    collection = get_collection()
    if VECTOR_STORE == "pgvector":
        return collection.list_documents()
    chunks_by_source = {}
    if collection.count() > 0:
        data = collection.get(include=["metadatas"])
        for meta in data.get("metadatas", []):
            source = meta.get("source", "unknown")
            info = chunks_by_source.setdefault(
                source,
                {"source": source, "doc_type": meta.get("doc_type", "engineering"), "chunks": 0},
            )
            info["chunks"] += 1

    results = []
    for path in list_data_files():
        info = chunks_by_source.get(path.name, {
            "source": path.name,
            "doc_type": classify_filename(path.name),
            "chunks": count_chunks_for_source(path.name),
        })
        info["size_bytes"] = path.stat().st_size
        results.append(info)

    return sorted(results, key=lambda item: item["source"].lower())
