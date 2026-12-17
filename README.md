# ASTU Assist

![screenshot](image.png)

**ASTU Assist** is an AI-powered information assistant and study companion built for students of **Adama Science and Technology University (ASTU)**.

It combines Retrieval-Augmented Generation (RAG) with a conversational interface to help students find university-related information and study from their own documents.

The project explores how AI, document processing, vector search, and full-stack web development can come together to build a useful academic tool.

## Features

### University Assistant
- Ask questions about ASTU and get conversational answers.
- Uses university-related documents as its knowledge source.
- Retrieves relevant information before generating responses.
- Provides source references to help users trace answers back to the supplied documents.

### Study Companion
- Create separate study sessions for different subjects or topics.
- Upload PDF documents and use them as the basis for your study conversations.
- Ask questions about uploaded materials.
- Retrieve relevant passages from your documents using semantic search.
- Keep study sessions separate so that information from one session does not interfere with another.

## How It Works

ASTU Assist uses **Retrieval-Augmented Generation (RAG)** to generate answers grounded in relevant documents.

Instead of relying entirely on an AI model's existing knowledge, the application first searches its document collection for relevant information and then provides that information to the language model as context.

The general workflow is:

1. **Document ingestion:** Text is extracted from uploaded documents and divided into smaller chunks.
2. **Embedding generation:** Each chunk is converted into a numerical vector using an embedding model.
3. **Storage:** The text, embeddings, and associated metadata are stored in a PostgreSQL database with pgvector.
4. **Retrieval:** When a user asks a question, the question is converted into an embedding and compared with stored document embeddings to find relevant chunks.
5. **Response generation:** The retrieved passages are sent to a language model through OpenRouter, which generates a response using the supplied context.

This allows the assistant to find relevant information based on meaning rather than relying only on exact keyword matches.

## Tech Stack

| Technology | Purpose |
|---|---|
| React | Building the interactive frontend |
| Vite | Frontend development and build tooling |
| Tailwind CSS | Styling and responsive UI |
| Python | Backend application and document processing |
| FastAPI | REST API and backend services |
| PostgreSQL | Relational database |
| Supabase | Database hosting and file storage |
| pgvector | Storing and searching document embeddings |
| LlamaIndex | Embedding integration and document-processing utilities |
| FastEmbed | Running the embedding model locally |
| BAAI/bge-small-en-v1.5 | Generating 384-dimensional text embeddings |
| OpenRouter | Accessing hosted language models |
| Render | Backend deployment |
| Vercel | Frontend deployment |

## Architecture

The application follows a frontend-backend-database architecture.

```text
                 User
                  |
                  v
           React + Vite
          (Frontend / UI)
                  |
             HTTP Requests
                  |
                  v
             FastAPI
              (Backend)
                  |
          +-------+-------+
          |               |
          v               v
      Supabase         OpenRouter
     PostgreSQL       Language Model
      + pgvector
          |
          v
    Document Chunks
    and Embeddings
```

The frontend communicates with the FastAPI backend through HTTP requests. The backend handles document processing, retrieval, session management, and communication with the language model.

## Project Structure

The project is organized into separate frontend and backend applications.

```text
astu-assist/
│
├── frontend/
│   ├── src/
│   │   └── App.jsx
│   ├── public/
│   └── ...
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── rag.py
│   │   ├── retrieval.py
│   │   ├── ingestion.py
│   │   ├── ingest.py
│   │   ├── embeddings.py
│   │   ├── chunking.py
│   │   ├── storage.py
│   │   ├── database.py
│   │   ├── llm.py
│   │   └── system_prompt.txt
│   │
│   └── ...
│
└── README.md
```

## Running Locally

To run ASTU Assist locally, you will need:

- Python 3.11 or a compatible version.
- Node.js and npm.
- A Supabase project.
- An OpenRouter API key.

### 1. Clone the repository

```bash
git clone https://github.com/natiked/astu-assist.git
cd astu-assist
```

### 2. Set up the backend

Navigate to the backend directory:

```bash
cd backend
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Configure the required environment variables using your local environment configuration.

Start the FastAPI server using the project's configured entry point.

### 3. Set up the frontend

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Configure the backend API URL in your frontend environment, then start the development server:

```bash
npm run dev
```

The application should now be accessible through the local development URL provided by Vite.

## Deployment

The application is deployed using:

- **Vercel** for the React frontend.
- **Render** for the FastAPI backend.
- **Supabase** for PostgreSQL, pgvector, and file storage.

The frontend communicates with the deployed backend through its configured API URL.

## Current Status

ASTU Assist is an ongoing project. Its core assistant and study companion workflows are functional, and development is continuing with a focus on improving document processing, retrieval, session management, and the overall user experience.

## Motivation

The goal of ASTU Assist is to make university information easier to access and academic materials easier to study.

Beyond the application itself, this project is also an opportunity to explore practical applications of AI and understand the engineering behind building a full-stack RAG system.
