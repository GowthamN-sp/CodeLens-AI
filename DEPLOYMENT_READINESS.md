# Deployment Readiness Report

**Assessment:** PARTIALLY VERIFIED

The repository is prepared for manual free-tier deployment, but cloud credentials, live provider availability, Neon pgvector behavior, and live Render/Vercel deployments remain manual verification items.

## Current verification — 2026-12-20

Assessment: production-demo candidate; a public application with user-managed documents still requires authentication and authorization. This review covers repository behavior and local checks, not a live deployment or a dependency vulnerability audit. The results here supersede the older test counts below.

Fixed in this review:

- Explicit re-indexing rebuilds unchanged documents for both stores. Changing a document category also updates the index instead of being ignored as a duplicate.
- Chroma replacements insert a fresh generation before deleting previous chunks, with cleanup on insertion failure. Regression tests cover partial writes and deletion failure before old chunks are removed.
- Filename normalization handles Windows and POSIX client paths consistently, rejects reserved and oversized names, and rejects path aliases on preview/delete/re-index routes.
- Upload validation checks the entire text for binary NUL bytes. Indexing and document-limit checks run in a worker thread, and upload files close after success or failure.
- Uploads may replace an existing document at the configured document limit. Duplicate responses report the collection's total chunk count consistently.
- PostgreSQL deletion leaves local files alone. Local deletion correctly reports success for an unindexed file. Document listing handles null legacy metadata and avoids redundant per-file database reads.

Verified locally:

| Check | Result |
|---|---|
| Backend regression suite | 85 passed, including an isolated real Chroma database test |
| Frontend suite | 11 passed across 3 test files |
| Frontend lint | Passed |
| Frontend production build | Passed |

The real Chroma test exercises upload, duplicate detection, forced re-indexing, category changes, and an injected partial insertion failure. It verifies that the previous indexed content and on-disk file survive that failure. Embeddings are supplied by a test double; this does not validate a live embedding model or LLM.

Release gaps remain: no account authentication or per-user authorization; the configured owner is shared; the IP limiter is process-local; live Groq, Neon, Render and Vercel checks remain outstanding. Keep public document mutations disabled. Chroma replacement and local file publication are not one transaction: crashes, partial deletion failures, concurrent writes or filesystem errors can still require reconciliation. PostgreSQL remains the production storage path with transactional replacement. This pass did not perform browser layout, load, recovery or live-provider testing.

## Initial Audit Findings

- PASS: FastAPI and React structure is modular and reusable.
- PASS: Existing local ChromaDB, Ollama, PDF/TXT ingestion, streaming, and RAG evaluation remain present.
- FAIL: Frontend API variable used an inconsistent name and production code contained a local fallback.
- FAIL: CORS was restricted only to local origins and had no production configuration.
- FAIL: No Groq provider or embedding abstraction was present.
- FAIL: No pgvector implementation or PostgreSQL persistence existed.
- FAIL: Upload, chat, evaluation, and mutations had no centralized rate limits or demo restrictions.
- FAIL: README contained local setup, clone, and troubleshooting instructions.
- FAIL: Render and Vercel deployment files were absent.

## Implemented Fixes

- Added environment-based Ollama/Groq provider selection and streaming error handling.
- Added Sentence Transformers and Hugging Face embedding provider abstraction.
- Added ChromaDB and PostgreSQL pgvector vector-store implementations.
- Added pgvector extension, chunk/document tables, indexes, owner filtering, and idempotent initialization.
- Added duplicate detection, safe filenames, PDF/TXT validation, file limits, deletion, and re-indexing.
- Added production CORS, environment mode, centralized exceptions, request rate limiting, and public-demo mutation restrictions.
- Added Render and Vercel configurations.
- Added local, production, and frontend environment examples.
- Rewrote README and added local/deployment documentation.
- Added focused backend tests.
- Added three fictional sample documents and persistent idempotent `public-demo` seeding.
- Added persistent UTC-day demo request quota and read-only public UI/API.
- Added quantized ONNX FastEmbed production provider; Hugging Face embeddings remain optional.
- Disabled evaluation execution in public demo mode while preserving local evaluation; aligned evaluation cases with seeded engineering sources.
- Changed database readiness failures to HTTP 503.
- Made PostgreSQL document replacement transactional; extracted text is stored once per document and legacy chunk metadata copies are removed at initialization.
- Updated optional Hugging Face embeddings to the supported HF Inference router path; FastEmbed remains the production default.
- Changed seeding to transaction-scoped advisory locking for Neon transaction pooling compatibility.
- Bounded the process-local rate limiter to 10,000 clients with 60-second idle expiry and rejection at capacity.
- Removed `data/GowthamN.pdf` from Git tracking without deleting its local copy.

## Files Created

- `TASKS.md`
- `.env.example`
- `.env.production.example`
- `render.yaml`
- `requirements-prod.txt`
- `frontend/vercel.json`
- `docs/LOCAL_DEVELOPMENT.md`
- `docs/DEPLOYMENT.md`
- `tests/test_production_paths.py`
- `tests/test_demo_readiness.py`
- `tests/test_deployment_regressions.py`
- `backend/seed_demo.py`
- `backend/services/demo_seeding.py`
- `data/demo_samples/sample-system-architecture.txt`
- `data/demo_samples/sample-rest-api-reference.txt`
- `data/demo_samples/sample-incident-analysis.txt`
- `DEPLOYMENT_READINESS.md`

## Files Modified

- `backend/config.py`
- `backend/main.py`
- `backend/api/chat.py`
- `backend/api/documents.py`
- `backend/api/health.py`
- `backend/api/evaluation.py`
- `evaluation/test_questions.json`
- `backend/services/embeddings.py`
- `backend/services/generation.py`
- `backend/services/ingestion.py`
- `backend/services/documents.py`
- `backend/services/vector_store.py`
- `frontend/src/services/api.js`
- `frontend/src/App.jsx`
- `frontend/src/pages/ChatPage.jsx`
- `frontend/src/pages/DocumentsPage.jsx`
- `frontend/src/components/chat/SuggestedQuestions.jsx`
- `frontend/src/components/chat/ChatComposer.jsx`
- `frontend/src/components/documents/DocumentList.jsx`
- `frontend/.env.example`
- `requirements.txt`
- `.gitignore`
- `data/README.md`
- `README.md`

## Final Architecture

- Frontend: React/Vite on Vercel
- API: FastAPI/Uvicorn on Render
- Database: Neon PostgreSQL with pgvector
- Vector chunks: pgvector in production or ChromaDB locally
- Embeddings: FastEmbed quantized ONNX (default production), optional Hugging Face hosted API, Sentence Transformers locally
- Generation: Groq in production or Ollama locally
- Streaming: NDJSON from FastAPI
- Documents: pgvector metadata/text persistence in production; existing local file/Chroma storage locally
- Demo seeding: idempotent CLI, executed before Uvicorn on each Render start and tracked in Neon
- Demo quota: atomic PostgreSQL usage counter, 50 shared requests per UTC day by default

## Required Environment Variables

Backend:

- `APP_ENV`
- `LLM_PROVIDER`
- `OLLAMA_BASE_URL`, `OLLAMA_MODEL` for Ollama
- `GROQ_API_KEY`, `GROQ_MODEL` for Groq
- `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`, `LLM_REQUEST_TIMEOUT`
- `VECTOR_STORE`, `DATABASE_URL`
- `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_API_KEY` or `HF_API_TOKEN`
- `EMBEDDING_DIMENSION`
- `FASTEMBED_THREADS`, `FASTEMBED_CACHE_DIR` for FastEmbed
- `DEMO_MODE`, `DEMO_UPLOADS_ENABLED`, `DEMO_OWNER_ID`
- `DEMO_DAILY_REQUEST_LIMIT`
- `CORS_ORIGINS`
- `MAX_UPLOAD_MB`, `MAX_DOCUMENTS_PER_OWNER`, `MAX_REQUESTS_PER_MINUTE`

Frontend:

- `VITE_API_BASE_URL`

## Database Migration Details

Pgvector initialization creates the extension, chunk table, document metadata table, owner/source/type indexes, and HNSW cosine index. Initialization is idempotent.

Initialization also removes legacy full-text copies from chunk metadata, retaining canonical text in the document table. Replacements commit document text and chunks together, rolling back on insertion failure. Seed locking uses `pg_advisory_xact_lock` with a transaction held open for the seed pass and releases on success or failure; live Neon pooling behavior remains unverified.

Existing ChromaDB vectors are intentionally unchanged and are not automatically migrated.

Changing embedding provider, model, or dimension requires re-indexing and compatible table dimensions. The configured default is 384 dimensions.

## Dependency Changes

- Added `httpx`
- Added `psycopg[binary]`
- Added `python-dotenv`
- Added `pytest`
- Added `fastembed>=0.9.1,<1` to local and production requirements; production does not install PyTorch or Sentence Transformers
- Production dependency installation and `pip check` passed on Python 3.11.15; Render is configured for Python 3.11.11
- The exact Python 3.11.11 patch was not installed locally; the Render build remains the patch-level compatibility check.
- Added production requirements in `requirements-prod.txt`
- Retained local Ollama, ChromaDB, and Sentence Transformers dependencies

## Security Improvements

- No credentials or secret values are stored in repository configuration.
- `.env`, virtual environments, uploads, caches, database directories, logs, and build output are ignored.
- Public demo uploads, deletion, and re-indexing are disabled in production by default and the UI presents the sample library read-only.
- CORS requires explicit configured origins.
- API docs are disabled in production.
- Production exceptions do not expose stack details.
- Chat usage is additionally capped by a persistent atomic PostgreSQL counter: 50 requests per `public-demo` owner per UTC day by default; the IP rate limit remains process-local.
- Uploaded filenames are sanitized and file types/content are validated.
- pgvector queries are scoped to `DEMO_OWNER_ID`/`OWNER_ID`.
- Prompt context remains retrieval-grounded and instructs insufficient-context handling.
- API keys remain backend-only.

## Test Results

| Check | Status | Evidence |
|---|---|---|
| Backend compile | PASS | Python compileall completed |
| Focused backend tests | PASS | 30 pytest tests passed (2 existing dependency deprecation warnings); includes demo/local evaluation, seeded sources, health 503, mocked replacement rollback, canonical text, hosted embedding route/shape, transaction-scoped seed lock release, and rate-limit bounds/expiry |
| Frontend build | PASS | Vite production build completed |
| Production dependency resolution | PASS | Clean `pip install -r requirements-prod.txt`, `pip check`, and app import on Python 3.11.15; Torch and Sentence Transformers absent |
| FastEmbed ONNX inference | PARTIALLY VERIFIED | FastEmbed 0.9.1; batch 2, dimension 384; process RSS 204.4 MiB on Windows; PyTorch not imported |
| Local Chroma startup | PARTIALLY VERIFIED | Existing implementation and health tests compile, but no full Ollama integration run |
| Groq streaming | NOT TESTED | Requires `GROQ_API_KEY` and account-specific model/quota access |
| Hugging Face embeddings | NOT TESTED | Requires provider token and live provider |
| Neon pgvector | NOT TESTED | Requires `DATABASE_URL` and live Neon database |
| Render deployment | NOT TESTED | Manual credentials/deployment required |
| Vercel deployment | NOT TESTED | Manual deployment required |
| Mobile UI validation | NOT TESTED | No browser automation performed |
| Secret history scan | PARTIALLY VERIFIED | Working-tree scan found no matching credential pattern; the PDF removal is staged, its local copy remains, and Git history was not rewritten |

## Remaining Limitations

- Authentication is intentionally not added; public demo mutation mode uses restriction rather than per-user accounts.
- The current `OWNER_ID` is shared for the public demo, so it is demo isolation rather than multi-user authentication.
- In-process rate limiting resets across Render restarts/instances.
- The limiter is capped at 10,000 client entries; idle entries expire after 60 seconds on the next limited request. New clients receive 429 at capacity instead of evicting active limits.
- Public-demo evaluation execution returns 403, preventing it from bypassing the persistent chat quota. Local evaluation requires the engineering sample documents indexed in its knowledge base.
- Hugging Face Inference API availability, model support, and quotas must be verified at deployment time.
- Groq's official catalog lists `openai/gpt-oss-20b` as active. Its public rate-limit page lists 30 RPM, 1,000 RPD, 8,000 TPM, and 200,000 TPD as the base limits; its model page lists $0.075/1M input and $0.30/1M output tokens (checked 2026-11-26). Account-specific access/free allowance was not tested. Do not treat it as guaranteed free.
- FastEmbed's supported-model catalog reports the quantized all-MiniLM-L6-v2 ONNX model at 384 dimensions and approximately 0.09 GB. The 204.4 MiB RSS measurement is local Windows evidence, not proof that the full Render service fits in the 512 MB free instance.
- Render Free has no remote shell/one-off jobs; the start command runs idempotent seeding before the API on every start. The model cache and filesystem are ephemeral and model download may repeat.
- Render free-tier cold starts, Neon storage/quota, provider quotas, and ephemeral behavior require live account checks.
- Existing uploaded personal documents remain local and must not be deployed or committed.

## Pending Manual Actions

- Rotate any credential found in repository history if a secret scan/history review identifies it.
- Create Neon database and pgvector role.
- Create Groq API key.
- Create Hugging Face token.
- Set exact Render and Vercel environment variables.
- Set exact Vercel origin in Render CORS.
- Confirm Vercel/Render free-tier account limits.
- Run live smoke tests and pgvector migration.
- Confirm Groq model access, free quota, and billing controls for the deployment account.
- Observe Render memory and startup timing after first deployment before claiming free-instance compatibility.
- Verify the first Render seed and PostgreSQL state using health/documents endpoints.
- The local copy of `data/GowthamN.pdf` remains; its staged Git change removes it from the next repository revision. Earlier Git history remains unchanged and may still contain it.
- Review all changes before push or deployment.

## Exact Render Settings

- Service name: `codelens-api`
- Runtime: Python
- Plan: Free
- Build: `pip install -r requirements-prod.txt`
- Start: `python -m backend.seed_demo && python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 1`
- Health check: `/api/health`
- Configuration file: `render.yaml`

## Exact Vercel Settings

- Root: `frontend`
- Framework: Vite
- Install: `npm ci`
- Build: `npm run build`
- Output: `dist`
- SPA rewrites: `/ (.*) -> /index.html`
- Environment: `VITE_API_BASE_URL=https://<render-service>.onrender.com`

## Deployment Readiness Assessment

- PASS: Implementation complete for all repository-local production paths
- PASS: Frontend build
- PASS: Focused backend tests
- PASS: Dependency and secret configuration structure
- PASS: No push or cloud deployment performed
- MANUAL ACTION REQUIRED: live credentials and cloud resources
- NOT TESTED: live Groq, Hugging Face, Neon pgvector, Render, and Vercel integrations
