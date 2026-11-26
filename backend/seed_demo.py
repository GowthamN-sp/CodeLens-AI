import json

from backend.services.demo_seeding import seed_demo_documents


def main() -> int:
    results = seed_demo_documents()
    print(json.dumps({"owner": "public-demo", "documents": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
