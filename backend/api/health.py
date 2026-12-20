from fastapi import APIRouter, HTTPException

from backend.config import (
    DEMO_MODE,
    DEMO_UPLOADS_ENABLED,
    EMBEDDING_PROVIDER,
    EMBEDDING_MODEL_NAME,
    GROQ_MODEL,
    LLM_PROVIDER,
    OLLAMA_MODEL,
    TOP_K,
    VECTOR_STORE,
)
from backend.services.vector_store import get_collection

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health():
    try:
        chunks = get_collection().count()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is not ready.") from exc
    return {
        "status": "ok",
        "llm_provider": LLM_PROVIDER,
        "llm_model": GROQ_MODEL if LLM_PROVIDER == "groq" else OLLAMA_MODEL,
        "ollama_model": OLLAMA_MODEL,
        "embedding_provider": EMBEDDING_PROVIDER,
        "embedding_model": EMBEDDING_MODEL_NAME,
        "vector_store": VECTOR_STORE,
        "top_k": TOP_K,
        "indexed_chunks": chunks,
        "streaming": True,
        "demo_mode": DEMO_MODE,
        "document_mutations_enabled": DEMO_UPLOADS_ENABLED and not DEMO_MODE,
        "readiness_scope": "database; provider availability is checked when used",
    }
