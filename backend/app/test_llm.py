
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.llm import generate_response


def main():
    messages = [
        {
            "role": "user",
            "content": "Explain what a semiconductor is in two sentences."
        }
    ]

    print("Sending request to OpenRouter...")

    answer = generate_response(messages)

    print("\n========== MODEL RESPONSE ==========")
    print(answer)


if __name__ == "__main__":
    main()
