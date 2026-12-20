import json
import logging
import time

import anyio

from fastapi import APIRouter, HTTPException, Request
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
def chat_stream(request: AskRequest, connection: Request):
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
            logger.warning("Could not reserve persistent public demo usage")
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

    async def events():
        started = time.perf_counter()
        provider = None
        try:
            yield json_line({"type": "stage", "stage": "Searching knowledge base"})
            chunks = await anyio.to_thread.run_sync(query_documents, request.question.strip(), request.doc_type)
            retrieval_ms = round((time.perf_counter() - started) * 1000, 1)
            yield json_line({"type": "retrieval", "count": len(chunks), "retrieval_ms": retrieval_ms})
            yield json_line({"type": "stage", "stage": "Preparing evidence"})
            if not chunks:
                yield json_line({"type": "sources", "sources": []})
                yield json_line({"type": "token", "content": NO_CONTEXT_MESSAGE})
                yield json_line({"type": "done", "grounded": False})
                return
            provider = stream_answer(request.question.strip(), chunks)
            sentinel = object()
            first_token_ms = None
            while not await connection.is_disconnected():
                # Shield an in-flight synchronous read before closing its generator.
                event = await anyio.to_thread.run_sync(lambda: next(provider, sentinel))
                if event is sentinel:
                    break
                if event["type"] == "sources":
                    yield json_line({"type": "stage", "stage": "Generating answer"})
                if event["type"] == "token" and first_token_ms is None:
                    first_token_ms = round((time.perf_counter() - started) * 1000, 1)
                yield json_line(event)
            yield json_line({"type": "done", "retrieval_ms": retrieval_ms,
                             "first_token_ms": first_token_ms,
                             "total_ms": round((time.perf_counter() - started) * 1000, 1)})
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
        finally:
            if provider is not None:
                provider.close()

    return StreamingResponse(events(), media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
