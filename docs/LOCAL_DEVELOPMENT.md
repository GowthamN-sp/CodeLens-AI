# Local Development

This guide describes the repository's local development configuration only. Use a virtual environment and keep secrets outside Git.

## Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer
- Ollama for local generation

The local ChromaDB data, documents, and vector indexes remain in the repository's existing `chroma_db/` and `data/` directories.

## Backend

Copy `.env.example` to `.env`, then install:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Local defaults use:

- `LLM_PROVIDER=ollama`
- `OLLAMA_MODEL=llama3.2:3b`
- `VECTOR_STORE=chroma`
- `EMBEDDING_PROVIDER=sentence_transformers`
- `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2`
- `EMBEDDING_DIMENSION=384`

Ollama must be running and the configured model must be installed.

## Frontend

Copy `frontend/.env.example` to `frontend/.env.local`, then install and run:

```powershell
cd frontend
npm ci
npm run dev
```

Set `VITE_API_BASE_URL=http://127.0.0.1:8000` for the local backend.

## Tests

```powershell
.\venv\Scripts\python.exe -m pytest tests -q
npm --prefix frontend run build
```
