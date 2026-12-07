
from llama_index.embeddings.fastembed import FastEmbedEmbedding


MODEL_NAME = "BAAI/bge-small-en-v1.5"


def get_embedding_model():
    """Load the local BGE embedding model."""
    return FastEmbedEmbedding(
        model_name=MODEL_NAME
    )


def embed_chunks(chunks, model):
    """Generate an embedding for every document chunk."""

    texts = [chunk["content"] for chunk in chunks]

    embeddings = model.get_text_embedding_batch(
        texts,
        show_progress=True
    )

    # Attach each embedding to its corresponding chunk
    for chunk, embedding in zip(chunks, embeddings):
        chunk["embedding"] = embedding

    return chunks
