import time

from fastapi import APIRouter, HTTPException
from pydantic import Field

from backend.api import chat
from backend.models.schemas import AskRequest
from backend.services.generation import build_prompt
from backend.services.retrieval import query_documents

router = APIRouter(prefix="/api/retrieval", tags=["retrieval"])


class RetrievalRequest(AskRequest):
    top_k: int = Field(default=3, ge=1, le=8)


@router.post("")
def retrieve(request: RetrievalRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Please enter a query.")
    if chat.DEMO_MODE:
        if request.top_k > 5:
            raise HTTPException(status_code=422, detail="Public retrieval is limited to five chunks.")
        if chat.VECTOR_STORE != "pgvector":
            raise HTTPException(status_code=503, detail="Public retrieval is unavailable.")
        try:
            allowed = chat.get_collection().consume_demo_request(chat.DEMO_DAILY_REQUEST_LIMIT)
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Public retrieval is unavailable.") from exc
        if not allowed:
            raise HTTPException(status_code=429, detail="Today's shared demo query limit has been reached.")
    started = time.perf_counter()
    try:
        chunks = query_documents(request.question.strip(), request.doc_type, request.top_k)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Retrieval is temporarily unavailable.") from exc
    _, sources = build_prompt(request.question, chunks)
    return {"sources": sources, "retrieval_ms": round((time.perf_counter() - started) * 1000, 1),
            "top_k": request.top_k, "score_type": "vector distance (lower is closer; not confidence)"}
