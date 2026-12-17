
-- Enable pgvector for storing and searching embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- Store document chunks and their embeddings
CREATE TABLE IF NOT EXISTS document_chunks (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    document_id TEXT NOT NULL,
    document_hash TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,

    file_name TEXT NOT NULL,
    page_number INTEGER,

    content TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE (document_id, chunk_index)
);

-- Index for vector similarity search
CREATE INDEX IF NOT EXISTS document_chunks_embedding_idx
ON document_chunks
USING hnsw (embedding vector_cosine_ops);


-- Retrieval 

CREATE OR REPLACE FUNCTION match_document_chunks(
    query_embedding VECTOR(384),
    match_count INTEGER DEFAULT 5
)
RETURNS TABLE (
    id BIGINT,
    document_id TEXT,
    file_name TEXT,
    page_number INTEGER,
    content TEXT,
    similarity FLOAT
)
LANGUAGE SQL
AS $$
    SELECT
        dc.id,
        dc.document_id,
        dc.file_name,
        dc.page_number,
        dc.content,
        1 - (dc.embedding <=> query_embedding) AS similarity
    FROM document_chunks dc
    ORDER BY dc.embedding <=> query_embedding
    LIMIT match_count;
$$;


---- Enabling Impotent Ingestion
CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    document_hash TEXT NOT NULL,
    file_name TEXT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

INSERT INTO documents (
    document_id,
    document_hash,
    file_name
)
SELECT DISTINCT ON (document_id)
    document_id,
    document_hash,
    file_name
FROM document_chunks
ORDER BY document_id, chunk_index DESC
ON CONFLICT (document_id) DO NOTHING;



-- Store chunks belonging exclusively to Study Companion documents.
CREATE TABLE IF NOT EXISTS study_document_chunks (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    document_id UUID NOT NULL
        REFERENCES study_documents(id) ON DELETE CASCADE,

    session_id UUID NOT NULL
        REFERENCES study_sessions(id) ON DELETE CASCADE,

    chunk_index INTEGER NOT NULL,
    file_name TEXT NOT NULL,
    page_number INTEGER,
    content TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (document_id, chunk_index)
);

-- Efficiently filter chunks by study session.
CREATE INDEX IF NOT EXISTS study_chunks_session_idx
ON study_document_chunks(session_id);

-- Efficient vector similarity searches.
CREATE INDEX IF NOT EXISTS study_chunks_embedding_idx
ON study_document_chunks
USING hnsw (embedding vector_cosine_ops);

-- Efficient document-specific lookups.
CREATE INDEX IF NOT EXISTS study_chunks_document_idx
ON study_document_chunks(document_id);
