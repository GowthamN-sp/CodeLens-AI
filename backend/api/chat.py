import json
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.config import DEMO_DAILY_REQUEST_LIMIT, DEMO_MODE, NO_CONTEXT_MESSAGE, VECTOR_STORE
from backend.models.schemas import AskRequest
from backend.services.generation import (
    GroqConfigurationError,
    GroqRequestError,
    OllamaConnectionError,
    OllamaModelNotFoundError,
    stream_answer,
)
from backend.services.retrieval import query_documents
from backend.services.vector_store import get_collection

router = APIRouter(prefix="/api/chat", tags=["chat"])
logger = logging.getLogger(__name__)


def json_line(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False) + "\n"


@router.post("/stream")
def chat_stream(request: AskRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Please enter a question.")
    if DEMO_MODE:
        if VECTOR_STORE != "pgvector":
            raise HTTPException(
                status_code=503,
                detail="The public demo is temporarily unavailable. Please try again later.",
            )
        try:
            within_quota = get_collection().consume_demo_request(DEMO_DAILY_REQUEST_LIMIT)
        except Exception as exc:
            logger.exception("Could not reserve persistent public demo usage")
            raise HTTPException(
                status_code=503,
                detail="The public demo is temporarily unavailable. Please try again later.",
            ) from exc
        if not within_quota:
            raise HTTPException(
                status_code=429,
                detail="Today's shared demo question limit has been reached. Please come back tomorrow.",
            )
    if get_collection().count() == 0:
        raise HTTPException(status_code=503, detail="The sample knowledge base is not ready yet. Please retry shortly.")

    try:
        chunks = query_documents(request.question.strip(), request.doc_type)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Document retrieval failed.") from exc

    def events():
        yield json_line({"type": "retrieval", "count": len(chunks)})
        if not chunks:
            yield json_line({"type": "sources", "sources": []})
            yield json_line({"type": "token", "content": NO_CONTEXT_MESSAGE})
            yield json_line({"type": "done"})
            return
        try:
            for event in stream_answer(request.question.strip(), chunks):
                yield json_line(event)
            yield json_line({"type": "done"})
        except OllamaModelNotFoundError as exc:
            yield json_line({"type": "error", "message": str(exc)})
        except OllamaConnectionError as exc:
            yield json_line({"type": "error", "message": str(exc)})
        except GroqConfigurationError as exc:
            yield json_line({"type": "error", "message": str(exc)})
        except GroqRequestError as exc:
            yield json_line({"type": "error", "message": str(exc)})
        except Exception:
            yield json_line({"type": "error", "message": "The RAG request failed."})

    return StreamingResponse(events(), media_type="application/x-ndjson", headers={"Cache-Control": "no-cache"})
