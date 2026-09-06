from backend.config import TOP_K
from backend.services.embeddings import embed_texts
from backend.services.vector_store import get_collection


def infer_doc_type(source: str) -> str:
    lower = source.lower()

    if any(marker in lower for marker in ("resume", "cv", "curriculum")):
        return "resume"

    # Files uploaded as engineering documents are already stored with
    # explicit metadata. This fallback is only for older records.
    return "engineering"


def ensure_metadata():
    collection = get_collection()

    if collection.count() == 0:
        return

    existing = collection.get(include=["metadatas"])

    updates = []

    for chunk_id, meta in zip(
        existing.get("ids", []),
        existing.get("metadatas", []),
    ):
        meta = dict(meta or {})

        if not meta.get("doc_type"):
            meta["doc_type"] = infer_doc_type(meta.get("source", ""))
            updates.append((chunk_id, meta))

    if updates:
        collection.update(
            ids=[item[0] for item in updates],
            metadatas=[item[1] for item in updates],
        )


def _count_matching_chunks(collection, doc_type: str) -> int:
    """
    ChromaDB collection.count() does not take a metadata filter.
    Use get(where=...) and count the returned IDs instead.
    """
    result = collection.get(
        where={"doc_type": doc_type},
        include=["metadatas"],
    )

    return len(result.get("ids", []))


def query_documents(
    question: str,
    doc_type: str = "all",
    n_results: int = TOP_K,
) -> list[dict]:
    collection = get_collection()
    ensure_metadata()

    total = collection.count()

    if total == 0:
        return []

    query_embedding = embed_texts([question])[0]

    kwargs = {
        "query_embeddings": [query_embedding],
        "n_results": min(n_results, total),
    }

    if doc_type in {"resume", "engineering", "other"}:
        matching = _count_matching_chunks(collection, doc_type)

        if matching == 0:
            return []

        kwargs["where"] = {"doc_type": doc_type}
        kwargs["n_results"] = min(n_results, matching)

    result = collection.query(**kwargs)

    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    chunks = []

    for text, meta, distance in zip(docs, metas, distances):
        meta = meta or {}

        chunks.append(
            {
                "text": text,
                "source": meta.get("source", "unknown"),
                "doc_type": meta.get(
                    "doc_type",
                    infer_doc_type(meta.get("source", "")),
                ),
                "chunk_index": meta.get("chunk_index"),
                "distance": distance,
            }
        )

    return chunks