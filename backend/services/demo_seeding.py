from backend.config import BASE_DIR, OWNER_ID, VECTOR_STORE
from backend.services.ingestion import content_hash, index_document_text
from backend.services.vector_store import get_collection

PUBLIC_DEMO_OWNER_ID = "public-demo"
SAMPLE_DIRECTORY = BASE_DIR / "data" / "demo_samples"


def seed_demo_documents() -> list[dict]:
    if VECTOR_STORE != "pgvector":
        raise RuntimeError("Demo sample seeding requires VECTOR_STORE=pgvector.")
    if OWNER_ID != PUBLIC_DEMO_OWNER_ID:
        raise RuntimeError("Set DEMO_OWNER_ID=public-demo before seeding sample documents.")

    store = get_collection()
    files = sorted(SAMPLE_DIRECTORY.glob("*.txt"))
    if not files:
        raise RuntimeError(f"No demo sample documents found in {SAMPLE_DIRECTORY}.")

    results = []
    with store.demo_seed_lock():
        for path in files:
            text = path.read_text(encoding="utf-8")
            digest = content_hash(text)
            if store.demo_seed_is_current(path.name, digest):
                results.append({"source": path.name, "status": "already_seeded"})
                continue
            result = index_document_text(path.name, text, "engineering", path.stat().st_size)
            store.mark_demo_seeded(path.name, digest)
            results.append({"source": path.name, "status": "seeded", **result})
    return results
