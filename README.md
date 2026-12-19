# CodeLens AI
**AI-Powered Engineering Knowledge Assistant**

CodeLens AI transforms technical documents into searchable, context-aware knowledge using Retrieval-Augmented Generation (RAG). It helps users ask natural-language questions across engineering documents and receive streaming answers grounded in retrieved source evidence.

**[Try the live demo](https://code-lens-ai-murex.vercel.app/)** · Pick a suggested question and watch the answer stream with citations from the sample documents. The demo is read-only, and the first request can take a minute.

![Frontend](https://img.shields.io/badge/Frontend-React-61DAFB)
![Backend](https://img.shields.io/badge/Backend-FastAPI-009688)
![RAG](https://img.shields.io/badge/Architecture-RAG-4B0082)

## Project Overview

Traditional keyword search often misses the context and relationships required to answer technical questions across documents. CodeLens AI combines semantic retrieval with a configurable AI provider to find relevant document sections and generate source-backed responses.

It is suitable for technical documentation search, engineering knowledge bases, incident report review, resume analysis, and portfolio demonstrations of applied AI Full Stack engineering.

## Key Features

- PDF and TXT document ingestion with validation
- Semantic search and metadata-aware document filtering
- Retrieval-Augmented Generation with source citations
- Streaming AI conversations
- Ollama for local development and Groq for cloud deployment
- ChromaDB locally and PostgreSQL pgvector in production
- Document duplicate detection, deletion, and re-indexing
- RAG evaluation against defined test cases
- Configurable CORS, request limits, upload limits, and public demo mode
- Read-only public demo with preloaded fictional engineering examples

## System Architecture

```mermaid
flowchart LR
    UI[React Frontend] -->|HTTP / NDJSON| API[FastAPI Backend]
    API --> Ingest[Document Processing]
    Ingest --> Extract[PDF / TXT Extraction]
    Extract --> Chunk[Text Chunking]
    Chunk --> Embed[Embedding Provider]
    Embed --> Vector[ChromaDB or PostgreSQL pgvector]
    UI -->|Question| API
    API --> QueryEmbed[Embedding Provider]
    QueryEmbed --> Retrieve[Semantic Retrieval]
    Vector --> Retrieve
    Retrieve --> Context[Context Construction]
    Context --> LLM[Ollama or Groq]
    LLM -->|Streaming tokens| API
    API -->|Answer and citations| UI
```

## RAG Workflow

```mermaid
flowchart LR
    A[Document ingestion] --> B[Text extraction]
    B --> C[Chunking]
    C --> D[Embedding generation]
    D --> E[Vector storage]
    E --> F[Semantic retrieval]
    F --> G[Context construction]
    G --> H[LLM generation]
    H --> I[Source-backed answer]
```

## Technology Stack

| Area | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| AI and RAG | Ollama, Groq, FastEmbed (ONNX Runtime), Sentence Transformers, Hugging Face Inference API |
| Database | ChromaDB, PostgreSQL, pgvector |
| Document processing | PyPDF |
| Deployment | Render, Vercel |
| Testing | pytest, Vite production build |

## Engineering Highlights

- Modular Ollama/Groq and local/hosted embedding provider abstractions
- Separate document ingestion, embedding, retrieval, generation, and storage services
- Persistent local ChromaDB and PostgreSQL pgvector implementations
- Streaming NDJSON responses with source metadata
- Transaction-oriented pgvector document initialization and idempotent schema setup
- Safe filename handling, content validation, duplicate detection, and upload limits
- Restricted public-demo mutations and centralized production error handling
- Environment-based CORS, provider, timeout, and resource configuration
- Idempotent PostgreSQL-backed public-demo seeding and daily request quota

## Live Demo

[Open the live demo](https://code-lens-ai-murex.vercel.app) · [API health check](https://codelens-api-72gr.onrender.com/api/health)

Try one of the suggested questions to see a streamed answer with citations from three preloaded engineering documents. The public demo is read-only. The React frontend runs on Vercel, the FastAPI backend runs on Render, and Neon PostgreSQL with pgvector stores the indexed content. Groq generates the answers.

The first request after inactivity may take a minute while the backend starts.

## Author

**Gowtham N**

AI Full Stack Developer

GitHub: [https://github.com/GowthamN-sp](https://github.com/GowthamN-sp)

LinkedIn: [https://www.linkedin.com/in/gowtham--n/](https://www.linkedin.com/in/gowtham--n/)
