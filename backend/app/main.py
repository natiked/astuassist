
import logging
import psycopg
import uuid

from typing import Literal
from fastapi import (
    FastAPI,
    HTTPException,
    Header,
    UploadFile,
    File,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.rag import answer_question, answer_study_question
from app.llm import OpenRouterError, OpenRouterTimeoutError

from app.database import (
    hash_owner_token,
    create_study_session,
    get_study_sessions,
    delete_study_session,
    verify_study_session_owner,
    create_study_document,
    get_study_documents,
    delete_study_document,
    save_study_chunks,
    update_study_document_status,
    save_study_message,
    get_study_messages,
)

from app.storage import upload_pdf, delete_pdf
from app.pdf_processor import extract_pdf_pages, PDFProcessingError

from app.chunking import chunk_pages
from app.embeddings import get_embedding_model, embed_chunks


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


app = FastAPI(
    title="ASTU Information Assistant",
    description="A document-based academic assistant.",
    version="0.3.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://astuassist.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# REQUEST AND RESPONSE MODELS
# ==========================================

class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class StudySessionCreate(BaseModel):
    title: str = "New study session"


class ChatRequest(BaseModel):
    question: str
    conversation_history: list[ConversationMessage] = Field(default_factory=list)


class Source(BaseModel):
    file_name: str
    page_number: int | None
    similarity: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():
    return {"status": "ON"}


# ==========================================
# UNIVERSITY ASSISTANT
# ==========================================

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    history = [
        message.model_dump()
        for message in request.conversation_history[-8:]
    ]

    try:
        result = answer_question(
            question,
            conversation_history=history
        )

        logger.info("Successfully generated an answer.")

        return result

    except OpenRouterTimeoutError:
        logger.exception("OpenRouter request timed out.")

        raise HTTPException(
            status_code=504,
            detail="The assistant took too long to respond. Please try again."
        )

    except OpenRouterError:
        logger.exception("OpenRouter generation failed.")

        raise HTTPException(
            status_code=502,
            detail="The assistant could not generate a response. Please try again."
        )

    except psycopg.Error:
        logger.exception("Database operation failed.")

        raise HTTPException(
            status_code=503,
            detail="The document database is temporarily unavailable."
        )

    except Exception:
        logger.exception("Unexpected error in the chat endpoint.")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred. Please try again."
        )


# ==========================================
# STUDY COMPANION: SESSIONS
# ==========================================

@app.post("/study/sessions")
def create_session(
    request: StudySessionCreate,
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    title = request.title.strip() or "New study session"

    try:
        return create_study_session(
            title,
            hash_owner_token(owner_token)
        )

    except psycopg.Error:
        logger.exception("Failed to create study session.")

        raise HTTPException(
            status_code=503,
            detail="Could not create study session."
        )


@app.get("/study/sessions")
def list_sessions(
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    try:
        return get_study_sessions(hash_owner_token(owner_token))

    except psycopg.Error:
        logger.exception("Failed to retrieve study sessions.")

        raise HTTPException(
            status_code=503,
            detail="Could not retrieve study sessions."
        )


@app.delete("/study/sessions/{session_id}")
def remove_session(
    session_id: str,
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    try:
        deleted = delete_study_session(
            session_id,
            hash_owner_token(owner_token)
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Study session not found."
            )

        return {"message": "Study session deleted successfully."}

    except psycopg.Error:
        logger.exception("Failed to delete study session.")

        raise HTTPException(
            status_code=503,
            detail="Could not delete study session."
        )


# ==========================================
# STUDY COMPANION: PDF UPLOAD AND PROCESSING
# ==========================================

@app.post("/study/sessions/{session_id}/documents")
async def upload_study_document(
    session_id: str,
    file: UploadFile = File(...),
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    owner_hash = hash_owner_token(owner_token)

    if not verify_study_session_owner(session_id, owner_hash):
        raise HTTPException(
            status_code=404,
            detail="Study session not found."
        )

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    file_bytes = await file.read()
    await file.close()

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="The PDF is empty."
        )

    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="PDF must be smaller than 10 MB."
        )

    if not file_bytes.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    # Extract PDF text page by page
    try:
        extracted = extract_pdf_pages(file_bytes)

    except PDFProcessingError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    # Generate a unique ID for the Storage path
    upload_id = str(uuid.uuid4())

    safe_file_name = (
        (file.filename or "document.pdf")
        .replace("/", "_")
        .replace("\\", "_")
    )

    storage_path = f"{session_id}/{upload_id}/{safe_file_name}"

    storage_uploaded = False
    document_created = False
    document_id = None

    try:
        # 1. Upload original PDF to Supabase Storage
        await upload_pdf(file_bytes, storage_path)
        storage_uploaded = True

        # 2. Create document metadata
        document = create_study_document(
            session_id=session_id,
            owner_token_hash=owner_hash,
            file_name=safe_file_name,
            storage_path=storage_path,
            file_size=len(file_bytes),
            page_text=extracted["pages"],
            page_count=extracted["page_count"]
        )

        if not document:
            raise HTTPException(
                status_code=404,
                detail="Study session not found."
            )

        document_created = True

        # IMPORTANT: Use the actual ID returned by PostgreSQL
        document_id = document["id"]

        # 3. Split extracted pages into chunks
        chunks = chunk_pages(extracted["pages"])

        if not chunks:
            raise ValueError(
                "No readable text was found in this PDF."
            )

        logger.info(
            "Created %s chunks for %s.",
            len(chunks),
            safe_file_name
        )

        # 4. Generate embeddings
        embedding_model = get_embedding_model()

        chunks = embed_chunks(
            chunks,
            embedding_model
        )

        logger.info(
            "Generated embeddings for %s.",
            safe_file_name
        )

        # 5. Save chunks and embeddings
        # This also marks the document as processed.
        save_study_chunks(
            document_id=document_id,
            session_id=session_id,
            file_name=safe_file_name,
            chunks=chunks
        )

        logger.info(
            "Successfully processed %s.",
            safe_file_name
        )

        document["status"] = "processed"
        document["chunk_count"] = len(chunks)

        return document

    except HTTPException:
        if storage_uploaded and not document_created:
            try:
                await delete_pdf(storage_path)
            except Exception:
                logger.exception("Storage cleanup failed.")

        raise

    except Exception:
        logger.exception(
            "Document processing failed for %s.",
            safe_file_name
        )

        if document_created and document_id:
            try:
                update_study_document_status(
                    document_id,
                    "failed"
                )
            except Exception:
                logger.exception(
                    "Could not update document status to failed."
                )

        elif storage_uploaded:
            try:
                await delete_pdf(storage_path)
            except Exception:
                logger.exception("Storage cleanup failed.")

        raise HTTPException(
            status_code=500,
            detail="The PDF was uploaded, but its processing failed."
        )


# ==========================================
# STUDY COMPANION: DOCUMENT LISTING
# ==========================================

@app.get("/study/sessions/{session_id}/documents")
def list_study_documents(
    session_id: str,
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    try:
        return get_study_documents(
            session_id,
            hash_owner_token(owner_token)
        )

    except psycopg.Error:
        logger.exception("Failed to list study documents.")

        raise HTTPException(
            status_code=503,
            detail="Could not retrieve documents."
        )


# ==========================================
# STUDY COMPANION: DOCUMENT DELETION
# ==========================================

@app.delete("/study/sessions/{session_id}/documents/{document_id}")
async def remove_study_document(
    session_id: str,
    document_id: str,
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    try:
        storage_path = delete_study_document(
            document_id,
            session_id,
            hash_owner_token(owner_token)
        )

        if not storage_path:
            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        try:
            await delete_pdf(storage_path)

        except Exception:
            logger.exception("Failed to remove PDF from Storage.")

            raise HTTPException(
                status_code=503,
                detail="Document record deleted, but its Storage file could not be removed."
            )

        return {"message": "Document deleted successfully."}

    except HTTPException:
        raise

    except psycopg.Error:
        logger.exception("Failed to delete study document.")

        raise HTTPException(
            status_code=503,
            detail="Could not delete document."
        )


# ==========================================
# STUDY COMPANION: CONVERSATION HISTORY
# ==========================================

@app.get("/study/sessions/{session_id}/messages")
def list_study_messages(
    session_id: str,
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    """Retrieve conversation history for an owned study session."""

    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    owner_hash = hash_owner_token(owner_token)

    try:
        if not verify_study_session_owner(session_id, owner_hash):
            raise HTTPException(
                status_code=404,
                detail="Study session not found."
            )

        return get_study_messages(
            session_id,
            owner_hash
        )

    except HTTPException:
        raise

    except psycopg.Error:
        logger.exception("Failed to retrieve study conversation.")

        raise HTTPException(
            status_code=503,
            detail="Could not retrieve conversation history."
        )


# ==========================================
# STUDY COMPANION: CHAT
# ==========================================

@app.post(
    "/study/sessions/{session_id}/chat",
    response_model=ChatResponse
)
def study_chat(
    session_id: str,
    request: ChatRequest,
    owner_token: str = Header(..., alias="X-Owner-Token")
):
    """Generate an answer using automatically retrieved conversation history."""

    if len(owner_token) < 32:
        raise HTTPException(
            status_code=400,
            detail="Invalid ownership token."
        )

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    owner_hash = hash_owner_token(owner_token)

    try:
        # 1. Verify session ownership
        if not verify_study_session_owner(session_id, owner_hash):
            raise HTTPException(
                status_code=404,
                detail="Study session not found."
            )

        # 2. Retrieve existing conversation from Supabase
        previous_messages = get_study_messages(
            session_id,
            owner_hash
        )

        # Use only the last 8 messages as LLM context
        history = [
            {
                "role": message["role"],
                "content": message["content"]
            }
            for message in previous_messages[-8:]
        ]

        # 3. Generate answer using previous messages
        result = answer_study_question(
            question=question,
            session_id=session_id,
            conversation_history=history
        )

        # 4. Save the user's question
        saved_question = save_study_message(
            session_id=session_id,
            owner_token_hash=owner_hash,
            role="user",
            content=question
        )

        if not saved_question:
            raise HTTPException(
                status_code=404,
                detail="Study session not found."
            )

        # 5. Save the assistant's answer
        saved_answer = save_study_message(
            session_id=session_id,
            owner_token_hash=owner_hash,
            role="assistant",
            content=result["answer"]
        )

        if not saved_answer:
            raise HTTPException(
                status_code=404,
                detail="Study session not found."
            )

        logger.info(
            "Study Companion conversation saved for session %s.",
            session_id
        )

        # 6. Return answer and sources
        return result

    except HTTPException:
        raise

    except OpenRouterTimeoutError:
        logger.exception("Study Companion OpenRouter request timed out.")

        raise HTTPException(
            status_code=504,
            detail="The assistant took too long to respond. Please try again."
        )

    except OpenRouterError:
        logger.exception("Study Companion OpenRouter generation failed.")

        raise HTTPException(
            status_code=502,
            detail="The assistant could not generate a response. Please try again."
        )

    except psycopg.Error:
        logger.exception("Study Companion database operation failed.")

        raise HTTPException(
            status_code=503,
            detail="The study database is temporarily unavailable."
        )

    except Exception:
        logger.exception("Unexpected Study Companion chat error.")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred. Please try again."
        )
