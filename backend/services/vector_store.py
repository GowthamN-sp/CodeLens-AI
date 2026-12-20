import json
import re
from functools import lru_cache
from contextlib import contextmanager

from backend.config import (
    CHROMA_DIR,
    COLLECTION_NAME,
    DATABASE_URL,
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_PROVIDER,
    OWNER_ID,
    PGVECTOR_DIMENSION,
    PGVECTOR_TABLE,
    VECTOR_STORE,
)


class PgVectorStore:
    def __init__(self):
        if not DATABASE_URL:
            raise RuntimeError("DATABASE_URL is required when VECTOR_STORE=pgvector.")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", PGVECTOR_TABLE):
            raise RuntimeError("PGVECTOR_TABLE contains invalid characters.")
        if PGVECTOR_DIMENSION < 1:
            raise RuntimeError("EMBEDDING_DIMENSION must be a positive integer.")
        self.table = PGVECTOR_TABLE
        self.dimension = PGVECTOR_DIMENSION
        self._initialize()

    def _connect(self):
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("PostgreSQL support is not installed.") from exc
        return psycopg.connect(DATABASE_URL)

    def _initialize(self):
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
                document_table = f"{self.table}_documents"
                cur.execute(
                    f"""CREATE TABLE IF NOT EXISTS {document_table} (
                        owner_id TEXT NOT NULL,
                        source TEXT NOT NULL,
                        doc_type TEXT NOT NULL,
                        document_hash TEXT,
                        extracted_text TEXT NOT NULL,
                        size_bytes INTEGER NOT NULL DEFAULT 0,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        PRIMARY KEY (owner_id, source)
                    )"""
                )
                cur.execute(
                    f"""CREATE TABLE IF NOT EXISTS {self.table} (
                        id TEXT PRIMARY KEY,
                        owner_id TEXT NOT NULL,
                        source TEXT NOT NULL,
                        doc_type TEXT NOT NULL,
                        chunk_index INTEGER NOT NULL,
                        document_chunk TEXT NOT NULL,
                        metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                        embedding vector({self.dimension}) NOT NULL
                    )"""
                )
                cur.execute(
                    f"CREATE INDEX IF NOT EXISTS {self.table}_owner_idx ON {self.table} (owner_id)"
                )
                cur.execute(
                    f"CREATE INDEX IF NOT EXISTS {self.table}_source_idx ON {self.table} (owner_id, source)"
                )
                cur.execute(
                    f"CREATE INDEX IF NOT EXISTS {self.table}_doc_type_idx ON {self.table} (owner_id, doc_type)"
                )
                cur.execute(
                    f"CREATE INDEX IF NOT EXISTS {self.table}_embedding_hnsw "
                    f"ON {self.table} USING hnsw (embedding vector_cosine_ops)"
                )
                cur.execute(
                    f"""CREATE TABLE IF NOT EXISTS {self.table}_settings (
                        setting_key TEXT PRIMARY KEY,
                        setting_value TEXT NOT NULL
                    )"""
                )
                cur.execute(
                    f"""CREATE TABLE IF NOT EXISTS {self.table}_demo_seed_state (
                        owner_id TEXT NOT NULL,
                        source TEXT NOT NULL,
                        document_hash TEXT NOT NULL,
                        seeded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        PRIMARY KEY (owner_id, source)
                    )"""
                )
                cur.execute(
                    f"""CREATE TABLE IF NOT EXISTS {self.table}_demo_usage_daily (
                        owner_id TEXT NOT NULL,
                        usage_date DATE NOT NULL,
                        request_count INTEGER NOT NULL,
                        PRIMARY KEY (owner_id, usage_date)
                    )"""
                )
                settings = {
                    "embedding_provider": EMBEDDING_PROVIDER,
                    "embedding_model": EMBEDDING_MODEL_NAME,
                    "embedding_dimension": str(EMBEDDING_DIMENSION),
                }
                for key, value in settings.items():
                    cur.execute(
                        f"INSERT INTO {self.table}_settings (setting_key, setting_value) "
                        "VALUES (%s, %s) ON CONFLICT (setting_key) DO NOTHING",
                        (key, value),
                    )
                cur.execute(f"SELECT setting_key, setting_value FROM {self.table}_settings")
                stored_settings = dict(cur.fetchall())
                if stored_settings != settings:
                    raise RuntimeError(
                        "Database embeddings were created with a different provider, model, or dimension. "
                        "Re-index into a clean vector table before changing embedding configuration."
                    )
                # Older versions also copied full document text into every chunk.
                # The documents table remains the canonical text used for re-indexing.
                cur.execute(
                    f"UPDATE {self.table} SET metadata = metadata - 'extracted_text' "
                    "WHERE metadata ? 'extracted_text'"
                )

    def count(self):
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT COUNT(*) FROM {self.table} WHERE owner_id = %s", (OWNER_ID,))
                return cur.fetchone()[0]

    def get(self, where=None, include=None, ids=None):
        clauses = ["owner_id = %s"]
        params = [OWNER_ID]
        if ids:
            clauses.append("id = ANY(%s)")
            params.append(ids)
        if where:
            if "source" in where:
                clauses.append("source = %s")
                params.append(where["source"])
            if "doc_type" in where:
                clauses.append("doc_type = %s")
                params.append(where["doc_type"])
        sql = f"SELECT id, source, doc_type, chunk_index, document_chunk, metadata FROM {self.table}"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = cur.fetchall()
        result = {"ids": [row[0] for row in rows]}
        if include is None or "documents" in include:
            result["documents"] = [row[4] for row in rows]
        if include is None or "metadatas" in include:
            result["metadatas"] = [dict(row[5] or {}) for row in rows]
        return result

    def replace_document(
        self, ids, documents, metadatas, embeddings, *,
        source, doc_type, document_hash, extracted_text, size_bytes,
    ):
        if not (len(ids) == len(documents) == len(metadatas) == len(embeddings)):
            raise ValueError("Vector-store inputs must contain the same number of chunks.")
        if any(len(embedding) != self.dimension for embedding in embeddings):
            raise ValueError(f"Stored embeddings must have exactly {self.dimension} dimensions.")
        with self._connect() as conn:
            with conn.cursor() as cur:
                # The upsert locks this document row, serializing replacements.
                # All writes share one transaction, including deletion of old chunks.
                cur.execute(
                    f"""INSERT INTO {self.table}_documents
                        (owner_id, source, doc_type, document_hash, extracted_text, size_bytes)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (owner_id, source) DO UPDATE SET
                            doc_type = EXCLUDED.doc_type,
                            document_hash = EXCLUDED.document_hash,
                            extracted_text = EXCLUDED.extracted_text,
                            size_bytes = EXCLUDED.size_bytes,
                            updated_at = NOW()""",
                    (OWNER_ID, source, doc_type, document_hash, extracted_text, size_bytes),
                )
                cur.execute(
                    f"DELETE FROM {self.table} WHERE owner_id = %s AND source = %s",
                    (OWNER_ID, source),
                )
                for chunk_id, text, metadata, embedding in zip(ids, documents, metadatas, embeddings):
                    metadata = {key: value for key, value in metadata.items() if key != "extracted_text"}
                    cur.execute(
                        f"""INSERT INTO {self.table}
                            (id, owner_id, source, doc_type, chunk_index, document_chunk, metadata, embedding)
                            VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, CAST(%s AS vector))
                            ON CONFLICT (id) DO UPDATE SET
                                owner_id = EXCLUDED.owner_id,
                                document_chunk = EXCLUDED.document_chunk,
                                metadata = EXCLUDED.metadata,
                                embedding = EXCLUDED.embedding""",
                        (
                            chunk_id,
                            OWNER_ID,
                            source,
                            doc_type,
                            metadata.get("chunk_index", 0),
                            text,
                            json.dumps(metadata),
                            "[" + ",".join(str(float(value)) for value in embedding) + "]",
                        ),
                    )

    def delete(self, ids=None, where=None):
        clauses = ["owner_id = %s"]
        params = [OWNER_ID]
        if ids:
            clauses.append("id = ANY(%s)")
            params.append(ids)
        if where:
            if "source" in where:
                clauses.append("source = %s")
                params.append(where["source"])
        if not clauses:
            return
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(f"DELETE FROM {self.table} WHERE " + " AND ".join(clauses), params)
                if where and "source" in where:
                    cur.execute(
                        f"DELETE FROM {self.table}_documents WHERE owner_id = %s AND source = %s",
                        (OWNER_ID, where["source"]),
                    )

    def get_document_text(self, source: str):
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"SELECT extracted_text, size_bytes FROM {self.table}_documents WHERE owner_id = %s AND source = %s",
                    (OWNER_ID, source),
                )
                row = cur.fetchone()
        return (row[0], row[1]) if row else (None, 0)

    @contextmanager
    def demo_seed_lock(self):
        # Keep the transaction open for the whole seed pass. Transaction pooling
        # pins this connection until exit and PostgreSQL releases the lock even
        # when seeding raises; no session-level state survives in PgBouncer.
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("codelens-demo-sample-seed",))
            yield

    def demo_seed_is_current(self, source: str, document_hash: str) -> bool:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""SELECT 1 FROM {self.table}_demo_seed_state s
                        WHERE s.owner_id = %s AND s.source = %s AND s.document_hash = %s
                          AND EXISTS (
                              SELECT 1 FROM {self.table}_documents d
                              WHERE d.owner_id = s.owner_id AND d.source = s.source
                          )
                          AND EXISTS (
                              SELECT 1 FROM {self.table} c
                              WHERE c.owner_id = s.owner_id AND c.source = s.source
                          )""",
                    (OWNER_ID, source, document_hash),
                )
                return cur.fetchone() is not None

    def mark_demo_seeded(self, source: str, document_hash: str):
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""INSERT INTO {self.table}_demo_seed_state (owner_id, source, document_hash)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (owner_id, source) DO UPDATE SET
                            document_hash = EXCLUDED.document_hash,
                            seeded_at = NOW()""",
                    (OWNER_ID, source, document_hash),
                )

    def consume_demo_request(self, daily_limit: int) -> bool:
        if daily_limit < 1:
            return False
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""INSERT INTO {self.table}_demo_usage_daily (owner_id, usage_date, request_count)
                        VALUES (%s, timezone('UTC', now())::date, 1)
                        ON CONFLICT (owner_id, usage_date) DO UPDATE SET
                            request_count = {self.table}_demo_usage_daily.request_count + 1
                        WHERE {self.table}_demo_usage_daily.request_count < %s
                        RETURNING request_count""",
                    (OWNER_ID, daily_limit),
                )
                return cur.fetchone() is not None

    def list_documents(self):
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""SELECT source, doc_type, size_bytes,
                               (SELECT COUNT(*) FROM {self.table} c
                                WHERE c.owner_id = d.owner_id AND c.source = d.source)
                        FROM {self.table}_documents d
                        WHERE owner_id = %s
                        ORDER BY lower(source)""",
                    (OWNER_ID,),
                )
                rows = cur.fetchall()
        return [
            {"source": row[0], "doc_type": row[1], "size_bytes": row[2], "chunks": row[3]}
            for row in rows
        ]

    def update(self, ids, metadatas):
        with self._connect() as conn:
            with conn.cursor() as cur:
                for chunk_id, metadata in zip(ids, metadatas):
                    cur.execute(
                        f"UPDATE {self.table} SET metadata = %s::jsonb, doc_type = %s "
                        "WHERE owner_id = %s AND id = %s",
                        (json.dumps(metadata), metadata.get("doc_type", "engineering"), OWNER_ID, chunk_id),
                    )

    def query(self, query_embeddings, n_results, where=None):
        embedding = "[" + ",".join(str(float(value)) for value in query_embeddings[0]) + "]"
        clauses = ["owner_id = %s"]
        params = [OWNER_ID]
        if where and "doc_type" in where:
            clauses.append("doc_type = %s")
            params.append(where["doc_type"])
        sql = f"""SELECT document_chunk, metadata, embedding <=> CAST(%s AS vector) AS distance
                  FROM {self.table}"""
        params = [embedding] + params
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY embedding <=> CAST(%s AS vector) LIMIT %s"
        params.extend([embedding, n_results])
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = cur.fetchall()
        return {
            "documents": [[row[0] for row in rows]],
            "metadatas": [[dict(row[1] or {}) for row in rows]],
            "distances": [[row[2] for row in rows]],
        }


_pg_store = None


@lru_cache(maxsize=1)
def get_collection():
    if VECTOR_STORE == "pgvector":
        global _pg_store
        if _pg_store is None:
            _pg_store = PgVectorStore()
        return _pg_store
    try:
        import chromadb
    except ImportError as exc:
        raise RuntimeError("ChromaDB support is not installed.") from exc
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(name=COLLECTION_NAME)
