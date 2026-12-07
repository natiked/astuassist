
from pathlib import Path
import re

from app.embeddings import get_embedding_model
from app.retrieval import retrieve_chunks
from app.llm import generate_response


# Load the system prompt
PROMPT_PATH = Path(__file__).parent / "system_prompt.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

# Load the embedding model once
embedding_model = get_embedding_model()


def answer_question(question, top_k=5):
    """Run the complete RAG pipeline for one independent question."""

    # 1. Retrieve relevant document chunks
    retrieved_chunks = retrieve_chunks(
        question,
        embedding_model,
        top_k=top_k
    )

    if not retrieved_chunks:
        return {
            "answer": "I couldn't find relevant information in the available documents.",
            "sources": []
        }

    # 2. Build document context with source references
    context_parts = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        page = chunk["page_number"]

        page_reference = (
            f"Page {page}" if page is not None
            else "Page unavailable"
        )

        context_parts.append(
            f"""
[Source {index}]
Filename: {chunk['file_name']}
{page_reference}

Content:
{chunk['content']}
"""
        )

    context = "\n".join(context_parts)

    # 3. Prepare the messages
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": f"""
Answer the following question using the supplied document context.

DOCUMENT CONTEXT:
{context}

QUESTION:
{question}
"""
        }
    ]

    # 4. Generate the answer
    answer = generate_response(messages)

    # 5. Extract source references used in the answer
    cited_numbers = re.findall(
        r"\[Source (\d+)\]",
        answer
    )

    # Remove duplicates while preserving order
    cited_numbers = list(dict.fromkeys(cited_numbers))

    # 6. Map references back to actual document metadata
    sources = []

    for number in cited_numbers:
        index = int(number) - 1

        # Ignore references that don't exist
        if 0 <= index < len(retrieved_chunks):
            chunk = retrieved_chunks[index]

            sources.append({
                "file_name": chunk["file_name"],
                "page_number": chunk["page_number"],
                "similarity": chunk["similarity"]
            })

    return {
        "answer": answer,
        "sources": sources
    }
