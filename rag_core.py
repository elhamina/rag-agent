import os
import re
import io
import json
import secrets
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate
from pypdf import PdfReader

load_dotenv()

EMBEDDINGS = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
LLM = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0)

PROMPT_TEMPLATE = """Use ONLY the following context to answer the question.
If the answer is not contained in the context, respond exactly with:
"I don't have information about that in my knowledge base."

Context:
{context}

Question: {question}

Answer:"""

PROMPT = PromptTemplate(template=PROMPT_TEMPLATE, input_variables=["context", "question"])

REGISTRY_FILE = "./tenant_registry.json"


def _load_registry() -> dict:
    """Loads the tenant registry (username -> {display_name, api_key}) from disk."""
    if not os.path.exists(REGISTRY_FILE):
        return {}
    with open(REGISTRY_FILE, "r") as f:
        return json.load(f)


def _save_registry(registry: dict):
    """Saves the tenant registry back to disk."""
    with open(REGISTRY_FILE, "w") as f:
        json.dump(registry, f, indent=2)


def sanitize_client_id(raw_id: str) -> str:
    """
    Cleans up a user-typed client_id so it's safe to use as a Chroma collection name.
    Chroma only allows letters, numbers, dots, underscores, hyphens (no spaces/symbols).
    """
    cleaned = re.sub(r'[^a-zA-Z0-9._-]', '_', raw_id.strip())
    return cleaned.strip('_')[:512]


def create_tenant(username: str) -> dict:
    """
    Registers a new tenant using a user-chosen unique username.
    Generates a secret API key required for all future access to this tenant.
    """
    clean_id = sanitize_client_id(username)

    if not clean_id:
        return {"success": False, "error": "Username can't be empty or invalid."}

    registry = _load_registry()

    if clean_id in registry:
        return {"success": False, "error": f"'{username}' is already taken. Please choose another."}

    api_key = secrets.token_hex(16)

    registry[clean_id] = {
        "display_name": username,
        "api_key": api_key,
    }
    _save_registry(registry)
    return {"success": True, "tenant_id": clean_id, "api_key": api_key}


def verify_api_key(tenant_id: str, api_key: str) -> bool:
    """Checks whether the given api_key matches this tenant's stored key."""
    registry = _load_registry()
    tenant = registry.get(tenant_id)
    if not tenant:
        return False
    return secrets.compare_digest(tenant.get("api_key", ""), api_key)


def list_tenants() -> dict:
    """Returns all registered tenants: {tenant_id: {display_name}} — api_key is NEVER included."""
    registry = _load_registry()
    return {tid: {"display_name": data["display_name"]} for tid, data in registry.items()}


def get_vectorstore(client_id: str):
    """Returns this client's isolated Chroma vector store (creates if new, loads if existing)."""
    client_id = sanitize_client_id(client_id)
    persist_dir = f"./chroma_db/{client_id}"
    return Chroma(
        collection_name=client_id,
        embedding_function=EMBEDDINGS,
        persist_directory=persist_dir,
    )


def tenant_exists(client_id: str) -> bool:
    """Checks whether this client already has a knowledge base on disk."""
    client_id = sanitize_client_id(client_id)
    return os.path.exists(f"./chroma_db/{client_id}")


def get_chunk_count(client_id: str) -> int:
    """Returns how many chunks of text are currently stored for this client."""
    vectorstore = get_vectorstore(client_id)
    return vectorstore._collection.count()


def add_text_to_knowledge_base(client_id: str, text: str) -> int:
    """Splits text into chunks, embeds them, and stores them in this client's vector store."""
    vectorstore = get_vectorstore(client_id)
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = splitter.create_documents([text])
    vectorstore.add_documents(docs)
    return len(docs)


def ask_question(client_id: str, question: str) -> str:
    """Answers a question using ONLY this client's stored knowledge."""
    vectorstore = get_vectorstore(client_id)
    qa_chain = RetrievalQA.from_chain_type(
        llm=LLM,
        retriever=vectorstore.as_retriever(search_kwargs={"k": 6}),
        chain_type_kwargs={"prompt": PROMPT}
    )
    result = qa_chain.invoke(question)
    return result["result"]


def extract_text_from_file(filename: str, file_bytes: bytes) -> str:
    """Extracts plain text from an uploaded file's raw bytes. Supports .txt and .pdf."""
    if filename.lower().endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore")

    elif filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text

    else:
        raise ValueError(f"Unsupported file type: {filename}. Only .txt and .pdf are supported.")