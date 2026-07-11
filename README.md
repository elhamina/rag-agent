# Multi-Tenant RAG Agent Platform

A commercial-style RAG (Retrieval-Augmented Generation) platform that lets multiple clients create isolated, scoped AI agents — each answering only from its own knowledge base.

## What it does

- Any user can create an account (username + auto-generated API key)
- Each account gets a fully isolated knowledge base — no data leaks between tenants
- Add knowledge by pasting text or uploading a `.txt`/`.pdf` file
- Ask questions — the agent answers **only** from that tenant's own content, and explicitly refuses if the answer isn't in there
- All knowledge-modifying and query endpoints require a valid API key

## Architecture
## Architecture

```mermaid
flowchart TD
    A[React frontend] -->|POST + x-api-key header| B[FastAPI backend]
    B --> C[Tenant registry<br/>id, key, name]
    B --> D[Chroma vector store<br/>isolated per tenant]
    B --> E[Gemini LLM + embeddings]
    D --> F[Scoped answer]
    E --> F
    F --> A
```

## Request workflow — asking a question

```mermaid
sequenceDiagram
    participant U as User (browser)
    participant F as React (handleAsk)
    participant A as FastAPI (/ask)
    participant R as rag_core.py
    participant C as Chroma
    participant G as Gemini LLM

    U->>F: Clicks "Ask"
    F->>A: POST /ask + x-api-key header
    A->>A: require_valid_key() checks registry
    A->>R: ask_question(client_id, question)
    R->>C: get_vectorstore(client_id)
    C-->>R: top relevant chunks
    R->>G: prompt + context + question
    G-->>R: generated answer
    R-->>A: answer text
    A-->>F: JSON response
    F-->>U: Displays answer
```
## Tech stack

- **Backend:** Python, FastAPI
- **LLM & embeddings:** Google Gemini (`gemini-flash-latest`, `gemini-embedding-001`)
- **Vector store:** ChromaDB (local, persistent, one isolated collection per tenant)
- **Orchestration:** LangChain (retrieval chain, text splitting, prompt templating)
- **Frontend:** React (Vite)
- **Auth:** Per-tenant API keys, verified on every protected request

## Setup

**Backend:**
```bash
cd rag-agent-demo
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Create a `.env` file with:
GOOGLE_API_KEY=your_gemini_api_key

Run the API:
```bash
uvicorn app:app --reload
```
API docs available at `http://127.0.0.1:8000/docs`

**Frontend:**
```bash
cd rag-frontend
npm install
npm run dev
```
Open `http://localhost:5173`

## Key design decisions

- **Tenant IDs are user-chosen, unique usernames** — avoids ambiguity from typos or case differences on returning logins.
- **Authentication uses per-tenant API keys** shown once at signup, verified on every protected request.
- **Scoped refusal is enforced via prompt design** — the LLM is explicitly instructed to refuse when context doesn't support an answer.
- **Chunking uses `RecursiveCharacterTextSplitter`** since real-world documents often lack clean paragraph breaks.

## Known limitations / next steps

- No production-grade auth (OAuth, sessions) — API keys are a lightweight stand-in
- Local file-based storage — would move to managed DB/cloud vector store for production
- No usage monitoring, billing, or admin dashboard yet