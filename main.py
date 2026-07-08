import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_chroma import Chroma
from langchain_text_splitters import CharacterTextSplitter
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate

load_dotenv()

# 1. Load the document
with open("data.txt", "r") as f:
    text = f.read()

# 2. Split into chunks
splitter = CharacterTextSplitter(chunk_size=200, chunk_overlap=20)
docs = splitter.create_documents([text])

# 3. Embed and store in Chroma (local vector DB)
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vectorstore = Chroma.from_documents(docs, embeddings)

# 4. Set up the LLM + retrieval chain
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0)




# Custom prompt to enforce scoped answering
prompt_template = """Use ONLY the following context to answer the question.
If the answer is not contained in the context, respond exactly with:
"I don't have information about that in my knowledge base."

Context:
{context}

Question: {question}

Answer:"""

PROMPT = PromptTemplate(template=prompt_template, input_variables=["context", "question"])

qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    retriever=vectorstore.as_retriever(),
    chain_type_kwargs={"prompt": PROMPT}
)

# 5. Ask a question
question = "What does Acme Robotics build?"
answer = qa_chain.invoke(question)
print(answer["result"])