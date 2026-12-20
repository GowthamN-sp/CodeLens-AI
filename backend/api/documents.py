from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from backend.config import DEMO_UPLOADS_ENABLED, DEMO_MODE, MAX_UPLOAD_MB, MAX_DOCUMENTS_PER_OWNER, VECTOR_STORE
from backend.models.schemas import StoredDocType
from backend.services.documents import list_documents, upload_and_index
from backend.services.ingestion import DATA_DIR, delete_document, index_document, index_document_text
from backend.services.vector_store import get_collection
from backend.utils.filenames import safe_filename, validate_source

router = APIRouter(prefix="/api/documents", tags=["documents"])


def checked_source(source: str) -> str:
    try:
        validate_source(source)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid document name.") from exc
    return source


def index_upload(filename: str, content: bytes, doc_type: StoredDocType) -> dict:
    source = safe_filename(filename)
    docs = list_documents()
    if len(docs) >= MAX_DOCUMENTS_PER_OWNER and not any(doc["source"] == source for doc in docs):
        raise HTTPException(status_code=429, detail="The demonstration document limit has been reached.")
    return upload_and_index(source, content, doc_type)


@router.get("")
def get_documents():
    return {"documents": list_documents()}


@router.get("/{source}/preview")
def preview_document(source: str):
    checked_source(source)
    docs = list_documents()
    if not any(doc["source"] == source for doc in docs):
        raise HTTPException(status_code=404, detail="Indexed document not found.")
    try:
        if VECTOR_STORE == "pgvector":
            text, _ = get_collection().get_document_text(source)
        else:
            # Only return indexed excerpts, never arbitrary files from disk.
            result = get_collection().get(where={"source": source}, include=["documents", "metadatas"])
            pairs = zip(result.get("documents", []), result.get("metadatas", []))
            text = "\n\n".join(t for t, _ in sorted(pairs, key=lambda pair: pair[1].get("chunk_index", 0)))
        return {"source": source, "text": (text or "")[:24000], "truncated": len(text or "") > 24000,
                "format": "extracted text; local previews can contain overlapping chunks"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Document preview is unavailable.") from exc


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), doc_type: StoredDocType = Form("engineering")):
    if DEMO_MODE or not DEMO_UPLOADS_ENABLED:
        raise HTTPException(status_code=403, detail="This public demo uses a read-only sample knowledge base.")
    try:
        content = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
        if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File exceeds the configured upload limit.")
        result = await run_in_threadpool(index_upload, file.filename or "document.txt", content, doc_type)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Indexing failed. The previous document was preserved where supported.") from exc
    finally:
        await file.close()

    return {
        "message": (
            f"{result['source']} is already indexed; duplicate upload ignored."
            if result.get("duplicate")
            else f"{result['source']} uploaded and indexed successfully."
        ),
        "source": result["source"],
        "doc_type": doc_type,
        "new_chunks": result["new_chunks"],
        "total_chunks": result["total_chunks"],
    }


@router.delete("/{source}")
def remove_document(source: str):
    if DEMO_MODE or not DEMO_UPLOADS_ENABLED:
        raise HTTPException(status_code=403, detail="This public demo uses a read-only sample knowledge base.")
    safe_source = checked_source(source)
    if not delete_document(safe_source):
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"message": f"{safe_source} deleted."}


@router.post("/{source}/reindex")
def reindex_document(source: str):
    if DEMO_MODE or not DEMO_UPLOADS_ENABLED:
        raise HTTPException(status_code=403, detail="This public demo uses a read-only sample knowledge base.")
    safe_source = checked_source(source)
    docs = list_documents()
    current = next((item for item in docs if item["source"] == safe_source), None)
    doc_type = current["doc_type"] if current else "engineering"
    try:
        if VECTOR_STORE == "pgvector":
            text, size_bytes = get_collection().get_document_text(safe_source)
            if text is None:
                raise HTTPException(status_code=404, detail="Document file not found.")
            result = index_document_text(safe_source, text, doc_type, size_bytes, force=True)
        else:
            path = DATA_DIR / safe_source
            if not path.exists():
                raise HTTPException(status_code=404, detail="Document file not found.")
            result = index_document(path, doc_type, force=True)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Re-indexing failed. Please check the configured services.") from exc
    return {"message": f"{safe_source} re-indexed.", **result}
