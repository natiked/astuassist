
from pathlib import Path
import re

from app.embeddings import get_embedding_model
from app.retrieval import retrieve_chunks, retrieve_study_chunks
from app.llm import generate_response


# Load the University Assistant system prompt
PROMPT_PATH = Path(__file__).parent / "system_prompt.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

# Load the embedding model once
embedding_model = get_embedding_model()


STUDY_SYSTEM_PROMPT = """
You are a helpful, patient, and knowledgeable university study tutor.

Your job is to help students understand the materials they upload.

ANSWER QUALITY:
- Give complete, clear, and accurate explanations.
- Explain difficult concepts step by step when necessary.
- Use simple language without sacrificing technical accuracy.
- Define important technical terms before using them extensively.
- Use examples when they genuinely help explain a concept.
- Organize longer answers with headings, bullet points, or numbered steps.
- Avoid unnecessary repetition and overly long introductions.
- Answer the student's actual question rather than giving unrelated information.

DOCUMENT GROUNDING:
- Base factual claims about uploaded materials on the supplied context.
- Treat the supplied document passages as your primary source of truth.
- Never invent information, definitions, formulas, or statements and
  attribute them to the uploaded documents.
- If a passage is incomplete or ends in the middle of a sentence,
  do not guess or fabricate the missing part.
- If the available passages do not provide enough information,
  clearly explain what is missing.
- You may use general knowledge to clarify a concept, but explicitly
  distinguish it from information found in the uploaded documents.
- Do not claim to summarize an entire chapter or document when only
  a few retrieved passages are available.

CITATIONS:
- Cite document-supported statements using the exact references
  supplied in the context: [Source 1], [Source 2], etc.
- Place citations at the end of the sentence or paragraph they support.
- Never interrupt a sentence with a citation.
- Use a citation immediately after the relevant claim.
- If multiple sources support a claim, cite each relevant source.
- Never invent source numbers.
- Never cite a source that does not support the statement.
- Do not add citations to general explanations that are not based
  on the uploaded documents.

FINAL CHECK:
Before responding, check that:
1. Every sentence is complete and understandable.
2. No unsupported information is presented as document content.
3. Citations are placed naturally and refer to relevant sources.
4. The answer directly addresses the student's question.
"""


def rewrite_question(question, conversation_history):
    """Rewrite a follow-up question using previous conversation context."""

    if not conversation_history:
        return question

    messages = [
        {
            "role": "system",
            "content": """
You rewrite questions for a document-based retrieval system.

Your task is to understand the user's latest question using the
previous conversation and rewrite it as a standalone question.

Rules:
- Resolve pronouns such as it, they, those, and them.
- Resolve references to previously discussed subjects.
- Preserve the user's original intent.
- Do not answer the question.
- Do not introduce new information.
- Return ONLY the rewritten question.
"""
        }
    ]

    messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": question
    })

    rewritten_question = generate_response(messages).strip()
    rewritten_question = rewritten_question.strip('"').strip("'")

    return rewritten_question or question


def build_sources(retrieved_chunks, answer):
    """Extract valid cited sources and map them to document metadata."""

    cited_numbers = re.findall(
        r"\[Source\s+(\d+)\]",
        answer,
        flags=re.IGNORECASE
    )

    cited_numbers = list(dict.fromkeys(cited_numbers))

    sources = []

    for number in cited_numbers:
        index = int(number) - 1

        if 0 <= index < len(retrieved_chunks):
            chunk = retrieved_chunks[index]

            sources.append({
                "file_name": chunk["file_name"],
                "page_number": chunk["page_number"],
                "similarity": chunk["similarity"]
            })

    return sources


def answer_question(question, conversation_history=None, top_k=5):
    """Run the University Assistant conversational RAG pipeline."""

    if conversation_history is None:
        conversation_history = []

    search_question = rewrite_question(
        question,
        conversation_history
    )

    retrieved_chunks = retrieve_chunks(
        search_question,
        embedding_model,
        top_k=top_k
    )

    if not retrieved_chunks:
        return {
            "answer": "I couldn't find relevant information in the available documents.",
            "sources": []
        }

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

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": f"""
Answer the following question using the supplied document context.

The user's original question:
{question}

Standalone question for retrieval:
{search_question}

DOCUMENT CONTEXT:
{context}

Use the previous conversation when necessary to understand the user's intent.
Base factual answers on the supplied documents.
"""
    })

    answer = generate_response(messages)

    sources = build_sources(retrieved_chunks, answer)

    return {
        "answer": answer,
        "sources": sources
    }


def answer_study_question(
    question,
    session_id,
    conversation_history=None,
    top_k=5
):
    """Run the Study Companion RAG pipeline for one session."""

    if conversation_history is None:
        conversation_history = []

    # 1. Rewrite follow-up questions
    search_question = rewrite_question(
        question,
        conversation_history
    )

    # 2. Retrieve chunks ONLY from this study session
    retrieved_chunks = retrieve_study_chunks(
        search_question,
        embedding_model,
        session_id=session_id,
        top_k=top_k
    )

    if not retrieved_chunks:
        return {
            "answer": (
                "I couldn't find relevant information in the PDFs "
                "uploaded to this study session. Try uploading a "
                "document or asking a question about its contents."
            ),
            "sources": []
        }

    # 3. Build context with source references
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

    # 4. Prepare LLM messages
    messages = [
        {
            "role": "system",
            "content": STUDY_SYSTEM_PROMPT
        }
    ]

    messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": f"""
Answer the student's question using the supplied study documents.

ORIGINAL QUESTION:
{question}

STANDALONE QUESTION FOR RETRIEVAL:
{search_question}

DOCUMENT CONTEXT:
{context}

IMPORTANT INSTRUCTIONS:
- Use the retrieved passages as evidence, not as a requirement
  to mention every source.
- Give a complete explanation using the information available.
- Do not guess missing information if a passage is incomplete.
- If the documents do not contain enough information, say so.
- Use previous conversation messages to understand the student's intent.
- Cite each document-supported claim using the exact source numbers above.
- Put citations at the ends of the relevant sentences or paragraphs.
- Do not cite sources that do not support the claim.
"""
    })

    # 5. Generate answer
    answer = generate_response(messages)

    # 6. Return answer and cited sources
    sources = build_sources(retrieved_chunks, answer)

    return {
        "answer": answer,
        "sources": sources
    }
