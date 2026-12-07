
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.embeddings import get_embedding_model
from app.retrieval import retrieve_chunks


def main():
    print("Loading embedding model...")
    model = get_embedding_model()

    questions = [
        "What is a semiconductor?",
        "What is the difference between conductors and insulators?",
        "Explain the atomic structure of semiconductor materials."
    ]

    for question in questions:
        print("\n" + "=" * 70)
        print(f"QUESTION: {question}")
        print("=" * 70)

        results = retrieve_chunks(question, model, top_k=3)

        for index, chunk in enumerate(results, start=1):
            print(f"\nResult {index}")
            print(f"File: {chunk['file_name']}")
            print(f"Page: {chunk['page_number']}")
            print(f"Similarity: {chunk['similarity']:.4f}")
            print(f"Content:\n{chunk['content'][:500]}")


if __name__ == "__main__":
    main()
