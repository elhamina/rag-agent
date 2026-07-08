from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from rag_core import (
    sanitize_client_id,
    tenant_exists,
    get_chunk_count,
    add_text_to_knowledge_base,
    ask_question,
)

app = FastAPI(title="Multi-Tenant RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite's default dev server port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Request body shapes (FastAPI uses these to validate incoming JSON) ---
class AddContentRequest(BaseModel):
    client_id: str
    text: str


class AskRequest(BaseModel):
    client_id: str
    question: str


# --- Endpoints ---

@app.get("/")
def root():
    """Simple health check — confirms the API is running."""
    return {"status": "RAG API is running"}


@app.get("/tenant/{client_id}")
def get_tenant_info(client_id: str):
    """Check if a tenant exists, and how many chunks are stored."""
    clean_id = sanitize_client_id(client_id)
    exists = tenant_exists(clean_id)
    chunks = get_chunk_count(clean_id) if exists else 0
    return {
        "client_id": clean_id,
        "exists": exists,
        "chunk_count": chunks,
    }


@app.post("/add-content")
def add_content(request: AddContentRequest):
    """Add text content to a client's knowledge base (creates tenant if new)."""
    clean_id = sanitize_client_id(request.client_id)
    added = add_text_to_knowledge_base(clean_id, request.text)
    return {
        "client_id": clean_id,
        "chunks_added": added,
    }


@app.post("/ask")
def ask(request: AskRequest):
    """Ask a question scoped to a specific client's knowledge base."""
    clean_id = sanitize_client_id(request.client_id)
    answer = ask_question(clean_id, request.question)
    return {
        "client_id": clean_id,
        "question": request.question,
        "answer": answer,
    }