# CodeLens AI Production Readiness Checklist

## Phase 1 - Audit and baseline
- [x] Inspect backend, frontend, RAG pipeline, dependencies, gitignore, and git history
- [x] Identify deployment blockers and security risks
- [x] Add this implementation checklist

## Phase 2 - Provider configuration and abstractions
- [x] Add environment-based backend configuration
- [x] Add Ollama and Groq LLM provider support
- [x] Preserve Ollama streaming and source-backed responses
- [x] Add hosted/local embedding provider abstraction
- [x] Add configurable timeouts, temperature, token limits, and dimension validation
- [x] Reuse existing local provider behavior by default

## Phase 3 - Vector store and document persistence
- [x] Preserve ChromaDB local storage
- [x] Add PostgreSQL pgvector implementation
- [x] Add idempotent database schema initialization
- [x] Store document metadata and chunks with document-specific filtering
- [x] Add duplicate detection, deletion, re-indexing, and owner isolation
- [x] Keep existing local ChromaDB data unchanged

## Phase 4 - Backend hardening
- [x] Restrict CORS and configure production mode
- [x] Add centralized exception handling and structured startup readiness
- [x] Add request size/input validation and request timeouts
- [x] Implement demo/restricted mutation mode
- [x] Add usage limits, processing status, and safe error handling
- [x] Update health endpoint with provider and vector readiness only

## Phase 5 - Frontend production readiness
- [x] Replace hardcoded API configuration
- [x] Update API error and cold-start handling
- [x] Preserve responsive layouts and document/chat/evaluation behavior
- [x] Add/verify loading, retry, empty, upload, delete, and streaming states
- [x] Add Vite SPA deployment configuration

## Phase 6 - Deployment configuration and environment
- [x] Add root render.yaml
- [x] Add frontend vercel.json
- [x] Add local and production environment examples
- [x] Expand gitignore for secrets, uploads, caches, and databases
- [x] Ensure no credentials or local databases are tracked

## Phase 7 - Documentation
- [x] Rewrite README for recruiters
- [x] Add docs/LOCAL_DEVELOPMENT.md
- [x] Add docs/DEPLOYMENT.md
- [x] Add DEPLOYMENT_READINESS.md with verified status

## Phase 8 - Testing and verification
- [x] Add focused backend tests with mock providers
- [x] Test health, invalid documents, extraction, chunking, and provider configuration paths
- [x] Test frontend build
- [x] Test local startup configuration
- [x] Record live integration as NOT TESTED unless credentials are provided
- [x] Run final git diff and secret scan

## Final improvement pass - 2026-11
- [x] Add three fictional architecture, REST API, and incident sample documents
- [x] Add idempotent PostgreSQL-backed public-demo seeding CLI and Render startup invocation
- [x] Keep public upload, delete, and re-index disabled; expose a read-only sample UI
- [x] Replace suggested questions with sample-document questions
- [x] Untrack `data/GowthamN.pdf` while preserving the local file
- [x] Verify Groq catalog; select `openai/gpt-oss-20b` and document metered pricing/account verification
- [x] Add FastEmbed quantized ONNX provider; retain hosted Hugging Face as optional
- [x] Validate embedding batch shape, dimension, numeric values, and database model/provider consistency
- [x] Pin Render to Python 3.11.11 and validate production dependencies on local Python 3.11.15
- [x] Add persistent atomic daily public-demo request quota
- [x] Add mocked tests for mutations, seeding, embeddings, owner isolation, quotas, streaming, and deployment settings
- [x] Verify README remains free of installation/local setup instructions
- [ ] Verify Groq account access/free allowance, Neon persistence, and Render memory/startup in live deployment
- [ ] User review before any push or deployment
