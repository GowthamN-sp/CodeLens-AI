import json
import sys

from backend.services.demo_seeding import seed_demo_documents


def main() -> int:
    if "--local" in sys.argv:
        from backend.config import DEMO_MODE, VECTOR_STORE
        from backend.services.demo_seeding import SAMPLE_DIRECTORY
        from backend.services.ingestion import index_document
        if DEMO_MODE or VECTOR_STORE != "chroma":
            raise RuntimeError("--local requires DEMO_MODE=false and VECTOR_STORE=chroma.")
        results = [index_document(path, "engineering") for path in sorted(SAMPLE_DIRECTORY.glob("*.txt"))]
        print(json.dumps({"owner": "local", "documents": results}, indent=2))
        return 0
    results = seed_demo_documents()
    print(json.dumps({"owner": "public-demo", "documents": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
