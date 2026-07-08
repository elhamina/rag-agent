import os
import re
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_chroma import Chroma
from langchain_text_splitters import CharacterTextSplitter
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate

load_dotenv()

# Shared embedding model (turns text into vectors for semantic search).
# Loaded once here so every function reuses the same instance instead of recreating it.
EMBEDDINGS = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

# Shared LLM (generates the actual answer text). temperature=0 = consistent, non-creative answers.
LLM = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0)

# The instruction template that forces the model to answer ONLY from retrieved context,
# and refuse clearly if the answer isn't in there. This is the "scoped answering" requirement.
PROMPT_TEMPLATE = """Use ONLY the following context to answer the question.
If the answer is not contained in the context, respond exactly with:
"I don't have information about that in my knowledge base."

Context:
{context}

Question: {question}

Answer:"""

PROMPT = PromptTemplate(template=PROMPT_TEMPLATE, input_variables=["context", "question"])


def sanitize_client_id(raw_id: str) -> str:
    """
    Cleans up a user-typed client_id so it's safe to use as a Chroma collection name.
    Chroma only allows letters, numbers, dots, underscores, hyphens (no spaces/symbols).
    Example: "Nimbus Freight Analytics" -> "Nimbus_Freight_Analytics"
    """
    cleaned = re.sub(r'[^a-zA-Z0-9._-]', '_', raw_id.strip())
    return cleaned.strip('_')[:512]


def get_vectorstore(client_id: str):
    """
    Returns this client's isolated Chroma vector store.
    If it already exists on disk, it loads it. If not, Chroma creates a new empty one.
    This is the core of multi-tenancy: each client_id = its own separate collection + folder.
    """
    client_id = sanitize_client_id(client_id)
    persist_dir = f"./chroma_db/{client_id}"
    return Chroma(
        collection_name=client_id,
        embedding_function=EMBEDDINGS,
        persist_directory=persist_dir,
    )


def tenant_exists(client_id: str) -> bool:
    """
    Checks whether this client already has a knowledge base on disk.
    Used to decide: is this a brand-new client, or someone returning?
    """
    client_id = sanitize_client_id(client_id)
    return os.path.exists(f"./chroma_db/{client_id}")


def get_chunk_count(client_id: str) -> int:
    """
    Returns how many chunks of text are currently stored for this client.
    Useful for showing "Welcome back, you have X chunks stored" type messages.
    """
    vectorstore = get_vectorstore(client_id)
    return vectorstore._collection.count()


def add_text_to_knowledge_base(client_id: str, text: str) -> int:
    """
    Takes raw text, splits it into small chunks, embeds each chunk, and stores
    it in this client's isolated vector store. Returns how many chunks were added.
    This is the "upload knowledge" step — later this can take PDF/file content too.
    """
    vectorstore = get_vectorstore(client_id)
    splitter = CharacterTextSplitter(chunk_size=200, chunk_overlap=20)
    docs = splitter.create_documents([text])
    vectorstore.add_documents(docs)
    return len(docs)


def ask_question(client_id: str, question: str) -> str:
    """
    Answers a question using ONLY this client's stored knowledge.
    Retrieves the most relevant chunks from their vector store, feeds them to the LLM
    along with the strict prompt, and returns the answer text.
    """
    vectorstore = get_vectorstore(client_id)
    qa_chain = RetrievalQA.from_chain_type(
        llm=LLM,
        retriever=vectorstore.as_retriever(),
        chain_type_kwargs={"prompt": PROMPT}
    )
    result = qa_chain.invoke(question)
    return result["result"]