import time
from collections import OrderedDict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.chat import router as chat_router
from backend.api.documents import router as documents_router
from backend.api.evaluation import router as evaluation_router
from backend.api.health import router as health_router
from backend.api.retrieval import router as retrieval_router
from backend.config import APP_ENV, CORS_ORIGINS, MAX_REQUESTS_PER_MINUTE, MAX_UPLOAD_MB

app = FastAPI(
    title="CodeLens AI API",
    version="3.0.0",
    description="Production-ready RAG backend with configurable LLM, embedding, and vector providers.",
    docs_url="/docs" if APP_ENV != "production" else None,
    redoc_url="/redoc" if APP_ENV != "production" else None,
)

app.include_router(health_router)
app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(evaluation_router)
app.include_router(retrieval_router)


_request_windows: OrderedDict[str, list[float]] = OrderedDict()
MAX_RATE_LIMIT_CLIENTS = 10_000


def allow_rate_limited_request(key: str, now: float) -> bool:
    # Entries are ordered by their last accepted request. Expire idle clients
    # before admitting new ones; reject at capacity rather than evict active limits.
    while _request_windows:
        oldest = next(iter(_request_windows))
        if now - _request_windows[oldest][-1] < 60:
            break
        _request_windows.popitem(last=False)
    window = [timestamp for timestamp in _request_windows.get(key, []) if now - timestamp < 60]
    if len(window) >= MAX_REQUESTS_PER_MINUTE:
        return False
    if key not in _request_windows and len(_request_windows) >= MAX_RATE_LIMIT_CLIENTS:
        return False
    window.append(now)
    _request_windows[key] = window
    _request_windows.move_to_end(key)
    return True


@app.middleware("http")
async def rate_limit_expensive_requests(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH"} and request.url.path.startswith("/api/"):
        limit = (MAX_UPLOAD_MB * 1024 * 1024 + 65536) if request.url.path == "/api/documents/upload" else 16384
        body = bytearray()
        async for piece in request.stream():
            if len(body) + len(piece) > limit:
                return JSONResponse(status_code=413, content={"detail": "Request body is too large."})
            body.extend(piece)
        request._body = bytes(body)
    if request.url.path.startswith(("/api/chat", "/api/retrieval", "/api/evaluation", "/api/documents/upload")):
        key = request.client.host if request.client else "unknown"
        if not allow_rate_limited_request(key, time.monotonic()):
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Please retry shortly."})
    return await call_next(request)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    if APP_ENV == "production":
        return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})
    return JSONResponse(status_code=500, content={"detail": str(exc)})


# Register after the request guards so their 413/429 responses also receive
# CORS headers. Browser preflight must not consume an application rate limit.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
