
import json

from app.database import get_connection


def retrieve_chunks(question, model, top_k=5):
    """Find the most relevant ASTU document chunks."""

    query_embedding = model.get_text_embedding(question)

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

    return [
        {
            "id": result[0],
            "document_id": result[1],
            "file_name": result[2],
            "page_number": result[3],
            "content": result[4],
            "similarity": float(result[5])
        }
        for result in results
    ]


def retrieve_study_chunks(question, model, session_id, top_k=5):
    """Find relevant chunks only within one study session."""

    query_embedding = model.get_text_embedding(question)

    query = """
        SELECT
            id,
            document_id,
            file_name,
            page_number,
            content,
            1 - (embedding <=> %s::vector) AS similarity
        FROM study_document_chunks
        WHERE session_id = %s
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
    """

    embedding_string = json.dumps(query_embedding)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (
                    embedding_string,
                    session_id,
                    embedding_string,
                    top_k
                )
            )
            results = cursor.fetchall()

    return [
        {
            "id": result[0],
            "document_id": result[1],
            "file_name": result[2],
            "page_number": result[3],
            "content": result[4],
            "similarity": float(result[5])
        }
        for result in results
    ]
