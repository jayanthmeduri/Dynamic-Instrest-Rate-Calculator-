import os
from dotenv import load_dotenv
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
import google.generativeai as genai
from langchain.prompts import PromptTemplate
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain.chains import StuffDocumentsChain
import re

# Load environment variables
def load():
    # load_dotenv()
    load_dotenv(dotenv_path="R:/download/Aku/Aku/dynamic_rag/jachurao/backend/.env")
    print(os.getenv("GOOGLE_API_KEY"))
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
    # embeddings = GoogleGenerativeAIEmbeddings(
    #     model="models/embedding-001",
    #     google_api_key=os.getenv("GOOGLE_API_KEY")  # explicitly pass it
    # )
    print("Google API Key loaded successfully.")

# --------- Text Loading and Chunking ----------
def load_text(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

def semantic_chunk_text(text, metadata=None):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        separators=["\n### ", "\n## ", "\n\n", "\n", ".", " ", ""]
    )
    if metadata is None:
        metadata = {"source": "generic_source"}
    return splitter.create_documents([text], metadatas=[metadata])

# --------- FAISS Index Creation ----------
def create_faiss_index(documents, embedding_model=None, save_path="faiss_index"):
    load()
    if embedding_model is None:
        embedding_model = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=os.getenv("GOOGLE_API_KEY")  
        )
    faiss_index = FAISS.from_documents(documents, embedding_model)
    faiss_index.save_local(save_path)
    return save_path

def build_index_from_file(text_file_path, index_save_path="faiss_index", metadata=None):
    text = load_text(text_file_path)
    documents = semantic_chunk_text(text, metadata)
    return create_faiss_index(documents, save_path=index_save_path)

# --------- Retrieval and Weight Extraction ----------
def retrieve_weights(faiss_path, text_file_path,save_path,bank,query="What are the weights used to calculate interests?"):
    load()
    build_index_from_file(text_file_path,save_path)
    embedding_model = GoogleGenerativeAIEmbeddings(
        model="models/embedding-001",
        google_api_key=os.getenv("GOOGLE_API_KEY")  # ✅ FIXED
    )
    db = FAISS.load_local(faiss_path, embedding_model, allow_dangerous_deserialization=True)

    retriever = db.as_retriever(search_kwargs={"k": 2})
    docs = retriever.invoke(query)

    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash")
    prompt = PromptTemplate.from_template(
        f'From the following context, extract the numerical weights for the {bank}'
        "as a Python list . Return only the list.\n\nContext:\n{context}"
    )

    chain = create_stuff_documents_chain(
        llm=model,
        prompt=prompt,
        document_variable_name="context"
    )

    result = chain.invoke({"context": docs})
    clean_result = re.sub(r"```(?:python)?\n?", "", result).strip("` \n")

    return clean_result

# --------- Main Execution ---------
def calculate_weights():
    load()
    text_file_path=r"R:/download/Aku/Aku/dynamic_rag/jachurao/backend/interest_calculation_explainers.txt"
    index_save_path="faiss_index/"

    faiss_path = "faiss_index"
    weights = retrieve_weights(faiss_path,text_file_path,index_save_path,"SBI")
    print(weights)

# calculate_weights()