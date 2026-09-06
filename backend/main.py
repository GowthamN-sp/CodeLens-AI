from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.chat import router as chat_router
from backend.api.documents import router as documents_router
from backend.api.evaluation import router as evaluation_router
from backend.api.health import router as health_router

app = FastAPI(
    title="CodeLens AI API",
    version="3.0.0",
    description="Local RAG backend powered by ChromaDB, Sentence Transformers, and Ollama.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(evaluation_router)
