from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CHROMA_DIR = BASE_DIR / "chroma_db"
EVALUATION_FILE = BASE_DIR / "evaluation" / "test_questions.json"

COLLECTION_NAME = "engineering_docs"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
OLLAMA_MODEL = "llama3.2:3b"
OLLAMA_KEEP_ALIVE = "10m"
SUPPORTED_EXTENSIONS = {".pdf", ".txt"}
CHUNK_SIZE_WORDS = 180
CHUNK_OVERLAP_WORDS = 36
TOP_K = 3
MAX_UPLOAD_MB = 10

NO_CONTEXT_MESSAGE = "I couldn't find enough information in the available documents."

SYSTEM_PROMPT = (
    "You are CodeLens AI, a grounded engineering and resume knowledge assistant. "
    "Answer the user's question using ONLY the supplied context. "
    "Do not use outside knowledge and do not invent details. "
    "Use citations like [1] or [2] matching the numbered sources in the context. "
    "If the context does not contain enough information, respond exactly with: "
    f'"{NO_CONTEXT_MESSAGE}"'
)
