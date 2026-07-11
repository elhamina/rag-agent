from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException
from rag_core import (
    sanitize_client_id, tenant_exists, get_chunk_count,
    add_text_to_knowledge_base, ask_question, extract_text_from_file,
    create_tenant, list_tenants, verify_api_key,
)

app = FastAPI(title="Multi-Tenant RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite's default dev server port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def require_valid_key(tenant_id: str, x_api_key: str = Header(...)):
    """Raises 401 if the provided API key doesn't match this tenant."""
    if not verify_api_key(tenant_id, x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key for this tenant.")

# --- Request body shapes (FastAPI uses these to validate incoming JSON) ---
class AddContentRequest(BaseModel):
    client_id: str
    text: str


class AskRequest(BaseModel):
    client_id: str
    question: str

class CreateTenantRequest(BaseModel):
    username: str

# --- Endpoints ---

@app.post("/create-tenant")
def create_tenant_endpoint(request: CreateTenantRequest):
    """Registers a new tenant with a user-chosen unique username."""
    result = create_tenant(request.username)
    if not result["success"]:
        return {"error": result["error"]}
    return {"tenant_id": result["tenant_id"], "api_key": result["api_key"], "message": "Tenant created successfully. Save your API key — it won't be shown again."}


@app.get("/")
def root():
    """Simple health check — confirms the API is running."""
    return {"status": "RAG API is running"}

@app.get("/verify-key/{tenant_id}")
def verify_key_endpoint(tenant_id: str, x_api_key: str = Header(...)):
    """Checks if the given api key is valid for this tenant. Used by login."""
    clean_id = sanitize_client_id(tenant_id)
    is_valid = verify_api_key(clean_id, x_api_key)
    return {"valid": is_valid}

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
def add_content(request: AddContentRequest, x_api_key: str = Header(...)):
    clean_id = sanitize_client_id(request.client_id)
    require_valid_key(clean_id, x_api_key)
    added = add_text_to_knowledge_base(clean_id, request.text)
    return {"client_id": clean_id, "chunks_added": added}


@app.post("/ask")
def ask(request: AskRequest, x_api_key: str = Header(...)):
    clean_id = sanitize_client_id(request.client_id)
    require_valid_key(clean_id, x_api_key)
    answer = ask_question(clean_id, request.question)
    return {"client_id": clean_id, "question": request.question, "answer": answer}


@app.post("/upload-file")
async def upload_file(
    client_id: str = Form(...),
    file: UploadFile = File(...),
    x_api_key: str = Header(...)):
    """Upload a .txt or .pdf file, extract its text, and add it to the client's knowledge base."""
    clean_id = sanitize_client_id(client_id)
    require_valid_key(clean_id, x_api_key)
    file_bytes = await file.read()

    try:
        text = extract_text_from_file(file.filename, file_bytes)
    except ValueError as e:
        return {"error": str(e)}

    if not text.strip():
        return {"error": "No extractable text found in this file."}

    added = add_text_to_knowledge_base(clean_id, text)
    return {
        "client_id": clean_id,
        "filename": file.filename,
        "chunks_added": added,
    }