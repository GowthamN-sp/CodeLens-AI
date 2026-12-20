# Deployment Guide

This guide covers manual deployment of CodeLens AI to Render, Vercel, Neon PostgreSQL, Groq, and a hosted embedding provider. No cloud resources are created by the application repository.

## 1. Required Accounts

- GitHub account for repository access
- Render Hobby account
- Vercel Hobby account
- Neon account
- Groq account
- Hugging Face account only if choosing its hosted embedding API instead of local ONNX inference

No paid plan or paid API is required to begin.

## 2. Neon PostgreSQL and pgvector

Create a Neon PostgreSQL project and database. Copy the pooled or direct connection string.

Seeding uses `pg_advisory_xact_lock` inside a transaction held open for the seed pass; it does not require session-level advisory locks. Both connection types are supported by this locking design. A separate connection performs seed reads/writes while the lock transaction remains open. Verify this path against the selected Neon endpoint before public release; live Neon integration has not been tested locally.

Enable pgvector in the database. The backend creates the extension and tables idempotently at startup or initialization. SQL executed:

- `CREATE EXTENSION IF NOT EXISTS vector`
- Chunk table and document metadata table
- Owner/source/type indexes

The configured schema uses `vector(384)` when `EMBEDDING_DIMENSION=384`.

## 3. Groq

Create a Groq API key. Keep it only in Render environment variables.

Set:

- `GROQ_API_KEY=<secret>`
- `GROQ_MODEL=openai/gpt-oss-20b`
- `LLM_PROVIDER=groq`

Checked against Groq's [official model catalog](https://console.groq.com/docs/models) and [rate limits](https://console.groq.com/docs/rate-limits) on 2026-11-26: `openai/gpt-oss-20b` is listed as an active production model. The public rate-limit page lists the base allowance for this model as 30 RPM, 1,000 RPD, 8,000 TPM, and 200,000 TPD; actual account limits can differ and must be checked in the account dashboard. Groq's [model page](https://console.groq.com/docs/model/openai/gpt-oss-20b) also lists metered pricing of $0.075 per million input tokens and $0.30 per million output tokens. Public documentation cannot confirm this account's model access or no-charge allowance without its API key. Check both quota and billing controls before deployment. Do not add a payment method unless you explicitly accept possible charges.

## 4. Embedding Provider

The production default uses FastEmbed's quantized ONNX Runtime implementation with:

- `EMBEDDING_PROVIDER=fastembed`
- `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2`
- `EMBEDDING_DIMENSION=384`
- `FASTEMBED_THREADS=1`
- `FASTEMBED_CACHE_DIR=/tmp/codelens-models`

FastEmbed's [supported-model list](https://qdrant.github.io/fastembed/examples/Supported_Models/) reports this ONNX model at 384 dimensions and approximately 0.09 GB model size. A local Windows inference measurement on Python 3.11.15 with FastEmbed 0.9.1 returned two 384-dimensional vectors, reached 204.4 MiB process RSS, and did not import PyTorch. Render's [Free web plan](https://render.com/docs/compute-plans) currently provides 512 MB RAM and 0.1 CPU. The local measurement is not a Render compatibility test; monitor the first Render boot and inference for memory pressure. The model download/cache is on Render's ephemeral filesystem and may be downloaded again after a restart or spin-down.

Hugging Face hosted feature extraction remains optional:

- `EMBEDDING_PROVIDER=huggingface`
- `HF_API_TOKEN=<secret>`
- Same `EMBEDDING_MODEL` and `EMBEDDING_DIMENSION`

The adapter posts to `https://router.huggingface.co/hf-inference/models/<model>/pipeline/feature-extraction`, matching the [HF Inference provider route](https://github.com/huggingface/huggingface_hub/blob/main/src/huggingface_hub/inference/_providers/hf_inference.py). Confirm the chosen model is served by that provider and returns the configured dimension. FastEmbed remains the production default; hosted API access is not live-verified.

Its quota and billing are account-specific and must be checked before use. Local Sentence Transformers remains available for development with:

- `EMBEDDING_PROVIDER=sentence_transformers`
- `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2`
- `EMBEDDING_DIMENSION=384`

The database stores the embedding provider, model, and dimension. A mismatch fails closed with a re-index instruction instead of mixing incompatible vectors. Use a new empty vector table when changing provider/model/dimension; re-index samples and all documents before switching traffic.

## 5. Sample Documents and Free-Tier Seeding

The fictional engineering documents in `data/demo_samples/` cover Northstar Analytics architecture, APIs, incidents, database design, deployment, onboarding, release notes and security policy. They are seeded into the `public-demo` owner.

Explicit command:

```powershell
python -m backend.seed_demo
```

The command requires `VECTOR_STORE=pgvector`, `DATABASE_URL=<Neon URL>`, and `DEMO_OWNER_ID=public-demo`. It uses a transaction-scoped PostgreSQL advisory lock and a persistent seed-state table, and checks for existing source chunks before indexing, so reruns and Render restarts do not create duplicate chunks. The lock is released on transaction commit or rollback, including when seeding fails.

Render Free does not provide Shell access or one-off jobs ([free-plan limitations](https://render.com/docs/free)). The configured Render `startCommand` therefore runs `python -m backend.seed_demo` before Uvicorn on every boot. This is the supported free-tier execution path; the operation is idempotent. Redeploy after changing sample content to run the seed step again.

## 5. Render

Create a Web Service from the GitHub repository with:

- Name: `codelens-api`
- Runtime: Python
- Plan: Free
- Build command: `pip install -r requirements-prod.txt`
- Start command: `python -m backend.seed_demo && python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 1`
- Health check path: `/api/health`
- Python: `3.11.11` (`PYTHON_VERSION`)

Repository structure is the repository root.
The clean production dependency set was installed and checked on Python `3.11.15` (same Python 3.11 minor line); the exact Render patch `3.11.11` was not installed locally. Render's build is the final patch-level compatibility check.

Required environment variables:

```text
APP_ENV=production
LLM_PROVIDER=groq
GROQ_API_KEY=<secret>
GROQ_MODEL=openai/gpt-oss-20b
VECTOR_STORE=pgvector
DATABASE_URL=<Neon secret>
EMBEDDING_PROVIDER=fastembed
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
FASTEMBED_THREADS=1
FASTEMBED_CACHE_DIR=/tmp/codelens-models
DEMO_MODE=true
DEMO_UPLOADS_ENABLED=false
DEMO_OWNER_ID=public-demo
DEMO_DAILY_REQUEST_LIMIT=50
CORS_ORIGINS=https://<project>.vercel.app
```

Optional values include `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`, `LLM_REQUEST_TIMEOUT`, `MAX_UPLOAD_MB`, `MAX_DOCUMENTS_PER_OWNER`, and `MAX_REQUESTS_PER_MINUTE`. Keep `DEMO_UPLOADS_ENABLED=false`; authentication is not implemented.

## 6. Vercel

Create a Vite project from the repository with frontend root `frontend`.

- Framework preset: Vite
- Install command: `npm ci`
- Build command: `npm run build`
- Output directory: `dist`

Set `VITE_API_BASE_URL=https://<render-service>.onrender.com`.

After the Vercel domain is known, update Render's `CORS_ORIGINS` exactly to that HTTPS origin. Frontend chat suggestions ask about the preloaded architecture, API, and incident documents.

## 7. Database Migration

Deploy the backend first. The pgvector implementation creates:

- `vector` extension
- `<PGVECTOR_TABLE>`
- `<PGVECTOR_TABLE>_documents`
- owner, source, and document-type indexes

Migration is idempotent and safe to repeat. Existing ChromaDB vectors are not automatically copied.

PostgreSQL initialization removes legacy `extracted_text` copies from chunk metadata; full text remains in the document table for re-indexing. Document replacement upserts that text once, deletes old chunks, and inserts new chunks in one transaction. Failed insertion rolls back the replacement, preserving the previous text and vectors. Local ChromaDB files are not migrated.

Because hosted embeddings may differ from local Sentence Transformers output, re-index documents after changing embedding provider or dimension. Confirm:

1. `EMBEDDING_MODEL` matches indexing and retrieval configuration.
2. `EMBEDDING_DIMENSION` matches the actual vectors.
3. pgvector table dimension matches `EMBEDDING_DIMENSION`.

## 8. Production Smoke Tests

After deployment, verify:

```text
GET /api/health
GET /api/documents
POST /api/chat/stream
OPTIONS preflight for the Vercel origin
```

For public demo mode, uploads, deletion, re-indexing, and `POST /api/evaluation/run` should return HTTP 403. Evaluation execution remains available locally with `DEMO_MODE=false`; its cases reference the three engineering sample documents, which must be indexed in the local knowledge base before running it. The shared `public-demo` owner has a persistent PostgreSQL quota of 50 chat requests per UTC day by default; reaching it returns HTTP 429 with a retry-tomorrow message. Adjust `DEMO_DAILY_REQUEST_LIMIT` cautiously after checking provider account limits. Reservation is atomic and consumed even if a provider call later fails.

`GET /api/health` returns HTTP 503 when the vector database cannot be queried; it does not verify live LLM access or embedding inference. Check the document list and a streamed question separately. The process-local rate limiter tracks at most 10,000 clients, expires idle entries after 60 seconds on the next limited request, and rejects new clients at capacity without evicting active limits. Its counters still reset on restart and are not shared across workers.

## 9. Common Errors

- Missing `DATABASE_URL`: configure Neon URL in Render.
- `psycopg` import failure: verify `requirements-prod.txt` installed.
- pgvector extension denied: enable or create it through the Neon role allowed for database setup.
- Groq 401: verify secret and key status.
- Groq 404: verify the configured model still exists.
- Groq 429: wait and retry; increase no paid plan automatically.
- Daily demo quota exhausted: the shared UTC-day limit is reached; retry tomorrow or deliberately adjust the configured cap.
- FastEmbed memory/startup pressure: inspect Render metrics/logs; the local measurement is not a production guarantee. Hosted Hugging Face embeddings are optional but have separate quota/billing.
- CORS failure: add only the exact Vercel HTTPS origin.
- Frontend API failure: set `VITE_API_BASE_URL` to the Render HTTPS origin.
- Dimension mismatch: use the same 384-dimension model for indexing and retrieval or re-create/re-index the pgvector tables.

## 10. Free-Tier Limitations

Free quotas and limits change. Verify current limits directly in Render, Vercel, Neon, Groq, and Hugging Face dashboards before relying on the demo. The Groq model page currently lists `openai/gpt-oss-20b` as active and metered, but this does not establish zero-cost access for the specific Groq account. Render Free web services have 512 MB RAM, 0.1 CPU, spin down after inactivity, and have ephemeral local storage; Neon Free limits and expiry must be checked in the Neon account. A Render Free Postgres database currently expires after 30 days, so choose a database plan/provider whose current limits meet the intended persistence needs.

No repository setting enables paid providers or automatically creates resources.

## 11. Cost and Recovery

Estimated infrastructure cost: ₹0 only if the selected database, hosting, and provider accounts remain within their free allowances and billing is not enabled. Groq currently lists `openai/gpt-oss-20b` with per-token prices, so zero cost is not guaranteed by the model listing; confirm the account's free allowance and billing settings before enabling public traffic.

Before changing providers, verify each service's current pricing and set provider-side usage controls where available. Render can be rolled back from its dashboard to the previous deploy. Neon supports snapshot/recovery features depending on plan. Re-deploy by re-running the same idempotent migration; if an embedding model changes, re-index vectors.
