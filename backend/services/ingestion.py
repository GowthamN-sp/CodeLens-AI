import hashlib
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from backend.config import (
    CHUNK_OVERLAP_WORDS,
    CHUNK_SIZE_WORDS,
    DATA_DIR,
    OWNER_ID,
    SUPPORTED_EXTENSIONS,
    VECTOR_STORE,
)
from backend.services.embeddings import embed_texts
from backend.services.vector_store import get_collection


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except (PdfReadError, ValueError) as exc:
            raise ValueError("The uploaded PDF is corrupted or unreadable.") from exc
    return path.read_text(encoding="utf-8", errors="ignore")


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE_WORDS, overlap: int = CHUNK_OVERLAP_WORDS) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = end - overlap
    return chunks


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def count_chunks_for_source(source: str) -> int:
    collection = get_collection()
    if collection.count() == 0:
        return 0
    result = collection.get(where={"source": source}, include=["metadatas"])
    return len(result.get("ids", []))


def index_document(path: Path, doc_type: str) -> dict:
    text = extract_text(path)
    return index_document_text(path.name, text, doc_type, path.stat().st_size)


def index_document_text(source: str, text: str, doc_type: str, size_bytes: int = 0) -> dict:
    if not text.strip():
        raise ValueError("No readable text was found in the document.")

    collection = get_collection()
    document_hash = content_hash(text)
    prefix = f"{OWNER_ID}::{source}::" if VECTOR_STORE == "pgvector" else f"{source}::"

    existing = collection.get(where={"source": source}, include=["metadatas"])
    old_ids = existing.get("ids", [])
    existing_metadata = existing.get("metadatas", []) or []
    if any(meta and meta.get("document_hash") == document_hash for meta in existing_metadata):
        return {
            "source": source,
            "new_chunks": 0,
            "total_chunks": count_chunks_for_source(source),
            "duplicate": True,
        }
    chunks = chunk_text(text)
    embeddings = embed_texts(chunks)
    ids = [f"{prefix}{document_hash}::{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "source": source,
            "chunk_index": i,
            "doc_type": doc_type,
            "owner_id": OWNER_ID,
            "document_hash": document_hash,
            "size_bytes": size_bytes,
        }
        for i in range(len(chunks))
    ]

    if chunks:
        if VECTOR_STORE == "pgvector":
            collection.replace_document(
                ids=ids, documents=chunks, metadatas=metadatas, embeddings=embeddings,
                source=source, doc_type=doc_type, document_hash=document_hash,
                extracted_text=text, size_bytes=size_bytes,
            )
        else:
            if old_ids:
                collection.delete(ids=old_ids)
            collection.add(ids=ids, documents=chunks, metadatas=metadatas, embeddings=embeddings)

    return {
        "source": source,
        "new_chunks": len(chunks),
        "total_chunks": collection.count(),
    }


def delete_document(source: str) -> bool:
    collection = get_collection()
    existing = collection.get(where={"source": source}, include=["metadatas"])
    ids = existing.get("ids", [])
    if ids:
        if VECTOR_STORE == "pgvector":
            collection.delete(ids=ids, where={"source": source})
        else:
            collection.delete(ids=ids)
    path = DATA_DIR / Path(source).name
    path.unlink(missing_ok=True)
    return bool(ids)


def list_data_files() -> list[Path]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(
        [p for p in DATA_DIR.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS],
        key=lambda p: p.name.lower(),
    )
