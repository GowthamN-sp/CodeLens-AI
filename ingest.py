"""Compatibility entry point for bulk indexing documents already stored in data/."""

from backend.services.documents import list_documents
from backend.services.ingestion import index_document, list_data_files
from backend.services.documents import classify_filename


def main():
    files = list_data_files()
    print("Loading documents...")
    print(f"Found {len(files)} documents.")
    if not files:
        print("No PDF or TXT files found in data/.")
        return
    created = 0
    print("Creating chunks and embeddings...")
    for path in files:
        result = index_document(path, classify_filename(path.name))
        created += result["new_chunks"]
    print(f"Created {created} chunks across {len(files)} documents.")
    print("Ingestion complete.")
    print(f"Total indexed chunks: {sum(item['chunks'] for item in list_documents())}")


if __name__ == "__main__":
    main()
