from pathlib import Path
import hashlib

from pypdf import PdfReader
from llama_index.core.node_parser import SentenceSplitter


# Chunking configuration
splitter = SentenceSplitter(
    chunk_size=512,
    chunk_overlap=64
)


def calculate_file_hash(file_path):
    """Generate a SHA-256 hash to identify document changes."""
    return hashlib.sha256(file_path.read_bytes()).hexdigest()


def extract_pdf(file_path):
    """Extract text from a PDF, keeping each page separate."""
    reader = PdfReader(str(file_path))

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if text.strip():
            pages.append({
                "text": text,
                "page_number": page_number
            })

    return pages


def extract_txt(file_path):
    """Extract text from a TXT file."""
    text = file_path.read_text(encoding="utf-8", errors="replace")

    if not text.strip():
        return []

    return [{
        "text": text,
        "page_number": None
    }]


def process_document(file_path, documents_dir):
    """Extract and split one document into chunks."""

    extension = file_path.suffix.lower()

    if extension == ".pdf":
        pages = extract_pdf(file_path)
    elif extension == ".txt":
        pages = extract_txt(file_path)
    else:
        return []

    document_id = file_path.relative_to(documents_dir).as_posix()
    document_hash = calculate_file_hash(file_path)

    chunks = []
    chunk_index = 0

    for page in pages:
        page_chunks = splitter.split_text(page["text"])

        for content in page_chunks:
            chunks.append({
                "document_id": document_id,
                "document_hash": document_hash,
                "file_name": file_path.name,
                "chunk_index": chunk_index,
                "content": content,
                "page_number": page["page_number"]
            })

            chunk_index += 1

    return chunks


def load_and_chunk_documents(documents_dir):
    """Process all supported documents in a directory."""

    documents_dir = Path(documents_dir)

    if not documents_dir.exists():
        raise FileNotFoundError(
            f"Documents directory not found: {documents_dir}"
        )

    supported_files = [
        path for path in documents_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pdf", ".txt"}
    ]

    all_chunks = []

    for file_path in sorted(supported_files):
        print(f"Processing: {file_path.name}")

        chunks = process_document(file_path, documents_dir)
        all_chunks.extend(chunks)

        print(f"  Created {len(chunks)} chunks")

    return all_chunks
