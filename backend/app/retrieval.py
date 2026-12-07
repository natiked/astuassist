
import json

from app.database import get_connection


def retrieve_chunks(question, model, top_k=5):
    """Find the most relevant document chunks for a question."""

    # 1. Convert the question into an embedding
    query_embedding = model.get_text_embedding(question)

    # 2. Search Supabase using pgvector
    query = """
        SELECT
            id,
            document_id,
            file_name,
            page_number,
            content,
            1 - (embedding <=> %s::vector) AS similarity
        FROM document_chunks
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
    """

    embedding_string = json.dumps(query_embedding)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (embedding_string, embedding_string, top_k)
            )

            results = cursor.fetchall()

    # 3. Convert database results into dictionaries
    chunks = []

    for result in results:
        chunks.append({
            "id": result[0],
            "document_id": result[1],
            "file_name": result[2],
            "page_number": result[3],
            "content": result[4],
            "similarity": float(result[5])
        })

    return chunks
