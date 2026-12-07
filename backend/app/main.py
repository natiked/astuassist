
import logging

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.rag import answer_question
from app.llm import OpenRouterError, OpenRouterTimeoutError


# Configure application logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


app = FastAPI(
    title="ASTU Information Assistant",
    description="A document-based academic assistant.",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request and response models
class ChatRequest(BaseModel):
    question: str


class Source(BaseModel):
    file_name: str
    page_number: int | None
    similarity: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]


@app.get("/health")
def health_check():
    return {"status": "ON"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        # Run the RAG pipeline
        result = answer_question(question)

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
