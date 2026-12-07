
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.rag import answer_question


def main():
    question = "What is a semiconductor, and how does it differ from a conductor?"

    print(f"\nQUESTION: {question}")
    print("\nGenerating answer...\n")

    result = answer_question(question)

    print("=" * 70)
    print("ANSWER")
    print("=" * 70)
    print(result["answer"])

    print("\n" + "=" * 70)
    print("RETRIEVED SOURCES")
    print("=" * 70)

    for source in result["sources"]:
        print(
            f"{source['file_name']} | "
            f"Page: {source['page_number']} | "
            f"Similarity: {source['similarity']:.4f}"
        )


if __name__ == "__main__":
    main()
