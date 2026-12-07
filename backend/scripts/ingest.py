
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion import process_document, calculate_file_hash
from app.embeddings import get_embedding_model, embed_chunks
from app.database import (
    get_document_hashes,
    replace_document,
    delete_missing_documents,
)


PROJECT_ROOT = BACKEND_DIR.parent
DOCUMENTS_DIR = PROJECT_ROOT / "data" / "documents"


def main():
    if not DOCUMENTS_DIR.exists():
        raise FileNotFoundError(
            f"Documents directory not found: {DOCUMENTS_DIR}"
        )

    supported_files = sorted([
        path
        for path in DOCUMENTS_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pdf", ".txt"}
    ])

    existing_documents = get_document_hashes()

    active_document_ids = set()
    model = None

    skipped = 0
    updated = 0

    print(f"Found {len(supported_files)} supported documents.\n")

    for file_path in supported_files:

        document_id = file_path.relative_to(
            DOCUMENTS_DIR
        ).as_posix()

        file_hash = calculate_file_hash(file_path)

        active_document_ids.add(document_id)

        # Skip documents that haven't changed
        if existing_documents.get(document_id) == file_hash:
            print(f"Unchanged: {file_path.name}")
            skipped += 1
            continue

        print(f"\nProcessing: {file_path.name}")

        chunks = process_document(file_path, DOCUMENTS_DIR)

        print(f"  Created {len(chunks)} chunks")

        # Load the embedding model only when needed
        if chunks:
            if model is None:
                print("\nLoading embedding model...")
                model = get_embedding_model()

            print("  Generating embeddings...")
            chunks = embed_chunks(chunks, model)

        # Replace old chunks and update document metadata
        replace_document(
            document_id,
            file_hash,
            file_path.name,
            chunks
        )

        updated += 1

    # Only run cleanup after all local documents were processed
    delete_missing_documents(list(active_document_ids))

    print("\n" + "=" * 40)
    print("INGESTION SUMMARY")
    print("=" * 40)
    print(f"Unchanged documents skipped: {skipped}")
    print(f"New/changed documents updated: {updated}")
    print(f"Total documents found: {len(supported_files)}")
    print("\nIngestion completed successfully!")


if __name__ == "__main__":
    main()
