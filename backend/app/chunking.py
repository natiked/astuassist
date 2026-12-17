
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


def chunk_pages(pages):
    """
    Split extracted PDF pages into chunks.
    Each chunk keeps its original PDF page number.
    """

    chunks = []
    chunk_index = 0

    for page in pages:
        text = page["content"].strip()
        page_number = page["page_number"]

        if not text:
            continue

        start = 0

        while start < len(text):
            end = min(start + CHUNK_SIZE, len(text))
            content = text[start:end].strip()

            if content:
                chunks.append({
                    "chunk_index": chunk_index,
                    "page_number": page_number,
                    "content": content
                })
                chunk_index += 1

            if end == len(text):
                break

            start = end - CHUNK_OVERLAP

    return chunks
