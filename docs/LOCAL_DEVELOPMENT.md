# Local Development

This guide describes the repository's local development configuration only. Use a virtual environment and keep secrets outside Git.

## Prerequisites

- Python 3.10 or newer
- Node.js 22.12 or newer (as required by `frontend/package.json`)
- Ollama for local generation

The local ChromaDB data, documents, and vector indexes remain in the repository's existing `chroma_db/` and `data/` directories.

## Backend

Copy `.env.example` to `.env`, then install:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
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

Vite can select port 5174 when 5173 is occupied. Backend development defaults
allow both ports on `localhost` and `127.0.0.1`. If you set `CORS_ORIGINS`
yourself, it replaces those defaults: include the exact origin shown in the
browser address bar, without a trailing slash, and restart the backend after
changing environment variables. Production requires an explicit frontend origin.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
npm --prefix frontend run test
npm --prefix frontend run lint
npm --prefix frontend run build
```

The document regression suite uses temporary files and deterministic test
embeddings. When ChromaDB is installed, it also verifies upload replacement and
failure recovery against an isolated real Chroma database. It does not call a
live embedding or generation provider.
