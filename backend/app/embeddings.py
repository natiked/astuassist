
from functools import lru_cache
from llama_index.embeddings.fastembed import FastEmbedEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def get_embedding_model():
    return FastEmbedEmbedding(model_name=MODEL_NAME)


def embed_chunks(chunks, model=None):
    if not chunks:
        return []

    if model is None:
        model = get_embedding_model()

    texts = [chunk["content"] for chunk in chunks]

    embeddings = model.get_text_embedding_batch(
        texts,
        show_progress=True
    )

    for chunk, embedding in zip(chunks, embeddings):
        chunk["embedding"] = embedding

    return chunks
