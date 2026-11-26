from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.config import DEMO_UPLOADS_ENABLED, MAX_DOCUMENTS_PER_OWNER, VECTOR_STORE
from backend.models.schemas import StoredDocType
from backend.services.documents import list_documents, upload_and_index
from backend.services.ingestion import DATA_DIR, delete_document, index_document, index_document_text
from backend.services.vector_store import get_collection

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("")
def get_documents():
    return {"documents": list_documents()}


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), doc_type: StoredDocType = Form("engineering")):
    if not DEMO_UPLOADS_ENABLED:
        raise HTTPException(status_code=403, detail="This public demo uses a read-only sample knowledge base.")
    if len(list_documents()) >= MAX_DOCUMENTS_PER_OWNER:
        raise HTTPException(status_code=429, detail="The demonstration document limit has been reached.")
    try:
        content = await file.read()
        result = upload_and_index(file.filename or "document.txt", content, doc_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Upload succeeded but indexing failed: {exc}") from exc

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
    if not DEMO_UPLOADS_ENABLED:
        raise HTTPException(status_code=403, detail="This public demo uses a read-only sample knowledge base.")
    safe_source = source.split("/")[-1].split("\\")[-1]
    if not delete_document(safe_source):
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"message": f"{safe_source} deleted."}


@router.post("/{source}/reindex")
def reindex_document(source: str):
    if not DEMO_UPLOADS_ENABLED:
        raise HTTPException(status_code=403, detail="This public demo uses a read-only sample knowledge base.")
    safe_source = source.split("/")[-1].split("\\")[-1]
    docs = list_documents()
    current = next((item for item in docs if item["source"] == safe_source), None)
    doc_type = current["doc_type"] if current else "engineering"
    try:
        if VECTOR_STORE == "pgvector":
            text, size_bytes = get_collection().get_document_text(safe_source)
            if text is None:
                raise HTTPException(status_code=404, detail="Document file not found.")
            result = index_document_text(safe_source, text, doc_type, size_bytes)
        else:
            path = DATA_DIR / safe_source
            if not path.exists():
                raise HTTPException(status_code=404, detail="Document file not found.")
            result = index_document(path, doc_type)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Re-indexing failed: {exc}") from exc
    return {"message": f"{safe_source} re-indexed.", **result}
