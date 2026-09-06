from fastapi import APIRouter

from backend.config import OLLAMA_MODEL, TOP_K
from backend.services.vector_store import get_collection

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health():
    try:
        chunks = get_collection().count()
    except Exception:
        chunks = 0
    return {
        "status": "ok",
        "ollama_model": OLLAMA_MODEL,
        "top_k": TOP_K,
        "indexed_chunks": chunks,
        "streaming": True,
    }
