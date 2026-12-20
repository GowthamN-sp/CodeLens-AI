# Product upgrade audit and plan

Audited 2026-12-19 before implementation: all tracked application, service, test, sample, configuration and deployment files. Existing architecture: React 18/Vite 6, FastAPI, Ollama/Groq, Sentence Transformers/FastEmbed/HF embeddings, Chroma/owner-scoped pgvector, synchronous provider generators transported as NDJSON. No authentication or conversational context is implemented.

Findings: state-only frontend navigation; false initial model/count/connection claims; no Markdown, keyboard send, stop cleanup on unmount, conversation management or evidence inspection; missing public landing/retrieval/architecture/settings routes; evaluation displays zeros before measurement; local uploads can overwrite original files before indexing succeeds; unbounded upload reads and JSON request bodies; raw indexing errors; repeated Chroma initialization and metadata scans; prompt lacks explicit untrusted-document instructions. Existing PostgreSQL replacement transactions, atomic daily quota, owner isolation, production read-only controls and Vercel rewrites must be preserved.

Implementation order:
1. Baseline verification, centralized dark/light tokens, buttons, routing, landing and workspace shell.
2. Genuine NDJSON streaming, cancellation, bounded local conversation persistence, Markdown and validated citations.
3. Searchable library, safe Markdown ingestion, expanded coherent Northstar fictional dataset, limited real retrieval endpoint.
4. Real Hit@K/MRR reports, architecture, request bounds, sanitized errors and provider cleanup.
5. Frontend/backend checks, browser/responsive verification, screenshots and accurate setup/deployment documentation.

Baseline test attempt: existing venv is stale (its base Python path no longer exists). Verification will use an available interpreter or a fresh isolated environment. No baseline results are assumed.
