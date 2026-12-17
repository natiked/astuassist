
import json
import os
import hashlib

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Create a connection to Supabase PostgreSQL."""

    database_url = os.getenv("SUPABASE_DB_URL")

    if not database_url:
        raise ValueError("SUPABASE_DB_URL is missing from .env")

    return psycopg.connect(database_url)


# ==========================================
# EXISTING UNIVERSITY ASSISTANT DATABASE
# ==========================================

def get_document_hashes():
    """Get hashes of previously ingested ASTU documents."""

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
    """Atomically replace an ASTU document's chunks and metadata."""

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
            cursor.execute(delete_query, (document_id,))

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

            cursor.execute(
                metadata_query,
                (document_id, document_hash, file_name)
            )

    print(f"Updated: {file_name} ({len(chunks)} chunks)")


def delete_missing_documents(active_document_ids):
    """Delete ASTU database records for documents no longer on disk."""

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


# ==========================================
# STUDY COMPANION: SESSION MANAGEMENT
# ==========================================

def hash_owner_token(token):
    """Hash a browser ownership token."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_study_session(title, owner_token_hash):
    """Create a new study session."""

    query = """
        INSERT INTO study_sessions (title, owner_token_hash)
        VALUES (%s, %s)
        RETURNING id, title, created_at, updated_at;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (title, owner_token_hash))
            result = cursor.fetchone()

    return {
        "id": str(result[0]),
        "title": result[1],
        "created_at": result[2],
        "updated_at": result[3],
    }


def get_study_sessions(owner_token_hash):
    """Retrieve sessions belonging to a browser owner."""

    query = """
        SELECT id, title, created_at, updated_at
        FROM study_sessions
        WHERE owner_token_hash = %s
        ORDER BY updated_at DESC;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (owner_token_hash,))
            results = cursor.fetchall()

    return [
        {
            "id": str(row[0]),
            "title": row[1],
            "created_at": row[2],
            "updated_at": row[3],
        }
        for row in results
    ]


def delete_study_session(session_id, owner_token_hash):
    """Delete a session only if it belongs to the owner."""

    query = """
        DELETE FROM study_sessions
        WHERE id = %s AND owner_token_hash = %s;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (session_id, owner_token_hash))
            return cursor.rowcount > 0


def verify_study_session_owner(session_id, owner_token_hash):
    """Check whether a session belongs to the owner."""

    query = """
        SELECT id
        FROM study_sessions
        WHERE id = %s AND owner_token_hash = %s;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (session_id, owner_token_hash))
            return cursor.fetchone() is not None


# ==========================================
# STUDY COMPANION: DOCUMENT MANAGEMENT
# ==========================================

def create_study_document(
    session_id,
    owner_token_hash,
    file_name,
    storage_path,
    file_size,
    page_text,
    page_count
):
    """Create document metadata with processing status."""

    query = """
        INSERT INTO study_documents (
            session_id,
            file_name,
            storage_path,
            file_size,
            page_text,
            page_count,
            status
        )
        SELECT id, %s, %s, %s, %s::jsonb, %s, 'processing'
        FROM study_sessions
        WHERE id = %s AND owner_token_hash = %s
        RETURNING id, session_id, file_name, file_size,
                  page_count, status, created_at;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (
                    file_name,
                    storage_path,
                    file_size,
                    json.dumps(page_text),
                    page_count,
                    session_id,
                    owner_token_hash
                )
            )
            result = cursor.fetchone()

    if not result:
        return None

    return {
        "id": str(result[0]),
        "session_id": str(result[1]),
        "file_name": result[2],
        "file_size": result[3],
        "page_count": result[4],
        "status": result[5],
        "created_at": result[6].isoformat()
    }


def save_study_chunks(document_id, session_id, file_name, chunks):
    """
    Save all embeddings for a study document.
    Mark the document processed only after insertion succeeds.
    """

    insert_query = """
        INSERT INTO study_document_chunks (
            document_id,
            session_id,
            chunk_index,
            file_name,
            page_number,
            content,
            embedding
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s::vector);
    """

    update_query = """
        UPDATE study_documents
        SET status = 'processed'
        WHERE id = %s AND session_id = %s;
    """

    rows = [
        (
            document_id,
            session_id,
            chunk["chunk_index"],
            file_name,
            chunk["page_number"],
            chunk["content"],
            json.dumps(chunk["embedding"])
        )
        for chunk in chunks
    ]

    with get_connection() as connection:
        with connection.cursor() as cursor:

            if rows:
                cursor.executemany(insert_query, rows)

            cursor.execute(update_query, (document_id, session_id))

            if cursor.rowcount == 0:
                raise ValueError("Study document was not found.")

    print(f"Saved {len(chunks)} study chunks for {file_name}.")


def update_study_document_status(document_id, status):
    """Update a study document's processing status."""

    if status not in ("uploaded", "processing", "processed", "failed"):
        raise ValueError("Invalid document status.")

    query = """
        UPDATE study_documents
        SET status = %s
        WHERE id = %s;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (status, document_id))


def get_study_documents(session_id, owner_token_hash):
    """List documents belonging to an owned session."""

    query = """
        SELECT
            d.id,
            d.file_name,
            d.file_size,
            d.page_count,
            d.status,
            d.created_at
        FROM study_documents d
        JOIN study_sessions s ON s.id = d.session_id
        WHERE s.id = %s AND s.owner_token_hash = %s
        ORDER BY d.created_at DESC;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (session_id, owner_token_hash))
            results = cursor.fetchall()

    return [
        {
            "id": str(row[0]),
            "file_name": row[1],
            "file_size": row[2],
            "page_count": row[3],
            "status": row[4],
            "created_at": row[5].isoformat()
        }
        for row in results
    ]


def delete_study_document(document_id, session_id, owner_token_hash):
    """Delete an owned document and return its Storage path."""

    query = """
        DELETE FROM study_documents d
        USING study_sessions s
        WHERE d.session_id = s.id
          AND d.id = %s
          AND s.id = %s
          AND s.owner_token_hash = %s
        RETURNING d.storage_path;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (document_id, session_id, owner_token_hash)
            )
            result = cursor.fetchone()

    return result[0] if result else None



# ==========================================
# STUDY COMPANION: CONVERSATION HISTORY
# ==========================================

def save_study_message(session_id, owner_token_hash, role, content):
    """Save a conversation message to an owned study session."""

    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role.")

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message content cannot be empty.")

    query = """
        INSERT INTO study_messages (
            session_id,
            role,
            content
        )
        SELECT id, %s, %s
        FROM study_sessions
        WHERE id = %s AND owner_token_hash = %s
        RETURNING id, session_id, role, content, created_at;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (role, content.strip(), session_id, owner_token_hash)
            )

            result = cursor.fetchone()

            if not result:
                return None

            # Update the session's activity timestamp
            cursor.execute(
                """
                UPDATE study_sessions
                SET updated_at = NOW()
                WHERE id = %s;
                """,
                (session_id,)
            )

    return {
        "id": result[0],
        "session_id": str(result[1]),
        "role": result[2],
        "content": result[3],
        "created_at": result[4].isoformat()
    }


def get_study_messages(session_id, owner_token_hash):
    """Retrieve all messages from an owned study session."""

    query = """
        SELECT
            m.id,
            m.session_id,
            m.role,
            m.content,
            m.created_at
        FROM study_messages m
        JOIN study_sessions s ON s.id = m.session_id
        WHERE s.id = %s
          AND s.owner_token_hash = %s
        ORDER BY m.created_at ASC, m.id ASC;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (session_id, owner_token_hash))
            results = cursor.fetchall()

    return [
        {
            "id": row[0],
            "session_id": str(row[1]),
            "role": row[2],
            "content": row[3],
            "created_at": row[4].isoformat()
        }
        for row in results
    ]
