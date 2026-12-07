
import json
import os

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Create a connection to Supabase PostgreSQL."""

    database_url = os.getenv("SUPABASE_DB_URL")

    if not database_url:
        raise ValueError("SUPABASE_DB_URL is missing from .env")

    return psycopg.connect(database_url)


def get_document_hashes():
    """Get the hashes of all previously ingested documents."""

    query = """
        SELECT document_id, document_hash
        FROM documents;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query)
            results = cursor.fetchall()

    return {
        document_id: document_hash
        for document_id, document_hash in results
    }


def replace_document(document_id, document_hash, file_name, chunks):
    """Atomically replace a document's chunks and update its metadata."""

    delete_query = """
        DELETE FROM document_chunks
        WHERE document_id = %s;
    """

    insert_query = """
        INSERT INTO document_chunks (
            document_id,
            document_hash,
            chunk_index,
            file_name,
            page_number,
            content,
            embedding
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s::vector);
    """

    metadata_query = """
        INSERT INTO documents (
            document_id,
            document_hash,
            file_name,
            updated_at
        )
        VALUES (%s, %s, %s, NOW())

        ON CONFLICT (document_id)
        DO UPDATE SET
            document_hash = EXCLUDED.document_hash,
            file_name = EXCLUDED.file_name,
            updated_at = NOW();
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # Remove previous chunks
            cursor.execute(delete_query, (document_id,))

            # Insert the newly generated chunks
            if chunks:
                rows = [
                    (
                        chunk["document_id"],
                        chunk["document_hash"],
                        chunk["chunk_index"],
                        chunk["file_name"],
                        chunk["page_number"],
                        chunk["content"],
                        json.dumps(chunk["embedding"])
                    )
                    for chunk in chunks
                ]

                cursor.executemany(insert_query, rows)

            # Update the document's metadata
            cursor.execute(
                metadata_query,
                (document_id, document_hash, file_name)
            )

    print(f"Updated: {file_name} ({len(chunks)} chunks)")


def delete_missing_documents(active_document_ids):
    """Delete database records for documents no longer on disk."""

    with get_connection() as connection:
        with connection.cursor() as cursor:

            if active_document_ids:
                cursor.execute(
                    """
                    DELETE FROM document_chunks
                    WHERE NOT (document_id = ANY(%s));
                    """,
                    (active_document_ids,)
                )

                cursor.execute(
                    """
                    DELETE FROM documents
                    WHERE NOT (document_id = ANY(%s));
                    """,
                    (active_document_ids,)
                )

            else:
                cursor.execute("DELETE FROM document_chunks;")
                cursor.execute("DELETE FROM documents;")

    print("Removed records for documents no longer present.")
