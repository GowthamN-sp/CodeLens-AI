# CodeLens AI

> AI-powered engineering knowledge assistant built with Retrieval-Augmented Generation (RAG).

CodeLens AI lets users upload engineering documents, resumes, architecture notes, and incident reports, then ask natural-language questions and receive grounded answers with source evidence.

The default setup runs locally using **Ollama**, so no paid LLM API key is required.

## Features

- Local AI chat powered by Ollama
- Retrieval-Augmented Generation (RAG)
- Upload PDF and TXT documents from the UI
- Semantic search using Sentence Transformers
- Persistent vector storage with ChromaDB
- Streaming AI responses
- Source-backed answers with retrieved evidence
- Resume / Engineering / Other document classification
- Re-index and delete documents
- RAG evaluation dashboard
- Local conversation history
- Local-first architecture

## Architecture

```text
React Frontend
      |
      | HTTP / NDJSON
      v
FastAPI Backend
      |
      +-------------------+-------------------+
      |                   |                   |
      v                   v                   v
Sentence             ChromaDB            Ollama
Transformers         Vector Store       llama3.2:3b
      |                   |                   |
      +-------------------+-------------------+
                          |
                          v
                 Grounded AI Response
```

### RAG Pipeline

```text
Upload Document
      ↓
Extract Text
      ↓
Chunk Document
      ↓
Generate Embeddings
      ↓
Store in ChromaDB
      ↓
User Question
      ↓
Query Embedding
      ↓
Retrieve Relevant Chunks
      ↓
Build Context
      ↓
Ollama LLM
      ↓
Streaming Answer + Sources
```

## Tech Stack

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- Uvicorn
- Pydantic

### AI / RAG
- Ollama
- `llama3.2:3b`
- Sentence Transformers
- `all-MiniLM-L6-v2`
- ChromaDB

### Document Processing
- PyPDF
- TXT parsing

## Project Structure

```text
codelens-ai/
├── backend/
│   ├── api/
│   │   ├── chat.py
│   │   ├── documents.py
│   │   ├── evaluation.py
│   │   └── health.py
│   ├── models/
│   │   └── schemas.py
│   ├── services/
│   │   ├── documents.py
│   │   ├── embeddings.py
│   │   ├── evaluation.py
│   │   ├── generation.py
│   │   ├── ingestion.py
│   │   ├── retrieval.py
│   │   └── vector_store.py
│   ├── config.py
│   └── main.py
├── frontend/
│   └── src/
│       ├── components/
│       ├── hooks/
│       ├── pages/
│       ├── services/
│       ├── App.jsx
│       ├── main.jsx
│       └── styles.css
├── data/
├── evaluation/
│   └── test_questions.json
├── ingest.py
├── requirements.txt
├── README.md
├── VERSION.txt
└── .gitignore
```

## Requirements

Install the following:

- Python 3.10+
- Node.js 18+
- Ollama
- Git

Verify:

```powershell
python --version
node --version
npm --version
ollama --version
```

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/YOUR_USERNAME/codelens-ai.git
cd codelens-ai
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create a Python virtual environment

```powershell
python -m venv venv
.env\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.env\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```powershell
pip install -r requirements.txt
```

### 4. Install the Ollama model

Make sure Ollama is running:

```powershell
ollama pull llama3.2:3b
```

Verify:

```powershell
ollama list
```

## Run the Application

Run the backend and frontend in separate terminals.

### Terminal 1 — Backend

From the project root:

```powershell
.env\Scripts\Activate.ps1
python -m uvicorn backend.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### Terminal 2 — Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

## Uploading Documents

Documents can be uploaded directly through the CodeLens AI interface.

1. Open **Documents**
2. Choose **Upload Document**
3. Select a PDF or TXT file
4. Select the document type
5. Click **Upload & Index**
6. Open **Knowledge Chat**
7. Ask questions about the uploaded content

The application automatically performs:

```text
Document
   ↓
Text Extraction
   ↓
Chunking
   ↓
Embedding Generation
   ↓
ChromaDB
```

## Example Questions

### Resume

```text
What projects have I built?
```

```text
Explain my Food Booking Web Application with Voice Assistance project.
```

```text
What technologies are mentioned in my resume?
```

### Engineering Documentation

```text
Explain the system architecture.
```

```text
What caused the incident?
```

```text
What are the important components of the system?
```

## Retrieval Configuration

| Setting | Value |
|---|---|
| Embedding model | `all-MiniLM-L6-v2` |
| LLM | `llama3.2:3b` |
| Vector database | ChromaDB |
| Top-K retrieval | 3 |
| Chunk size | 180 words |
| Chunk overlap | 36 words |
| Maximum upload size | 10 MB |

## Streaming Responses

CodeLens AI streams the model response instead of waiting for the complete answer.

```text
User Question
      ↓
Retrieve Context
      ↓
Ollama Generation
      ↓
Token 1 ──┐
Token 2   │
Token 3   │──→ React UI
Token 4   │
Token 5 ──┘
```

## Source Evidence

Each grounded response can show the documents and chunks used to generate the answer.

This helps users understand where the response came from and demonstrates the retrieval step of the RAG pipeline.

## RAG Evaluation

The application includes an evaluation section for testing retrieval quality.

Evaluation can measure:

- Expected source
- Retrieved source
- Source match
- Pass / fail
- Response latency

Evaluation cases are stored in:

```text
evaluation/test_questions.json
```

## API Endpoints

```http
GET /api/health
GET /api/documents
POST /api/documents/upload
DELETE /api/documents/{source}
POST /api/documents/{source}/reindex
POST /api/chat/stream
GET /api/evaluation/cases
POST /api/evaluation/run
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## Privacy / Local-First Design

CodeLens AI is designed around a local-first architecture.

Documents are processed locally and stored in the local ChromaDB instance. LLM inference is performed through Ollama on the local machine.

No OpenAI, Anthropic, or other paid API key is required for the default setup.

**Do not commit private documents, API keys, `.env` files, virtual environments, or generated vector databases to GitHub.**

## Troubleshooting

### Ollama model not found

```powershell
ollama list
ollama pull llama3.2:3b
```

### Test Ollama

```powershell
ollama run llama3.2:3b
```

### Backend issue

```powershell
.env\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

### Frontend issue

```powershell
cd frontend
npm install
npm run dev
```

## Current Limitations

- Local Ollama inference can be slow on CPU-only systems.
- ChromaDB is currently local.
- Uploaded files are stored on the local filesystem.
- The default model is smaller than most cloud LLMs.
- Production deployment requires changes to storage and inference infrastructure.

## Future Improvements

- [ ] Authentication and user accounts
- [ ] PostgreSQL metadata storage
- [ ] Hosted vector database
- [ ] Cloud deployment
- [ ] DOCX and Markdown support
- [ ] Hybrid keyword + semantic retrieval
- [ ] Reranking retrieved chunks
- [ ] Backend conversation persistence
- [ ] Advanced RAG evaluation metrics
- [ ] Multiple local LLM models
- [ ] Model selection from the UI
- [ ] Document preview
- [ ] Citation highlighting
- [ ] Automated evaluation pipeline

## Why This Project?

CodeLens AI demonstrates practical implementation of a modern AI application instead of simply calling an LLM API.

It combines:

- Full-stack development
- React
- FastAPI
- REST APIs
- Vector databases
- Embeddings
- Semantic search
- Retrieval-Augmented Generation
- Local LLM inference
- Streaming responses
- Document processing
- Source attribution
- RAG evaluation

This makes it relevant for **Full Stack Developer, AI Engineer, GenAI Engineer, and RAG-focused roles**.

## Author

**Gowtham N**

Full Stack Developer | AI / GenAI Enthusiast

### Projects

- Multi-Provider AI Chatbot Platform
- Food Booking Web Application with Voice Assistance
- Blue Collar Job Portal
- CodeLens AI — Engineering Knowledge Assistant

## License

This project is available for educational and portfolio purposes.

Add an appropriate open-source license to the repository if you plan to distribute the project publicly.
