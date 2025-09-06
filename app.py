from flask import Flask, request, jsonify, render_template
import pandas as pd
import pyodbc
import os
import warnings
import re
import wikipedia
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import CharacterTextSplitter
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

# Set up
os.environ["GOOGLE_API_KEY"] = "AIzaSyAuwxCHtF_abICL2OTqPvJj_4hz-ymr93U"  # Replace with your Gemini API Key
warnings.filterwarnings("ignore")
wikipedia.set_lang("en")

app = Flask(__name__)

# Connect to SQL Server and load data
def fetch_data_from_sql():
    try:
        conn = pyodbc.connect(
            r'DRIVER={ODBC Driver 17 for SQL Server};'
            r'SERVER=LAPTOP-A457CGJD\SQLEXPRESS;'
            r'DATABASE=ipl;'
            r'Trusted_Connection=yes;'
        )
        df = pd.read_sql("SELECT * FROM [dbo].[Best]", conn)
        print(f"✅ Loaded {len(df)} rows from SQL.")
        return df
    except Exception as e:
        print("❌ SQL Connection Failed:", e)
        return pd.DataFrame()

# Load SQL data and prepare embeddings
df = fetch_data_from_sql()
qa_chain = None

if not df.empty:
    # Combine all rows into a single text for embeddings
    text_data = "\n".join(df.astype(str).apply(lambda row: " | ".join(row), axis=1))
    documents = CharacterTextSplitter(chunk_size=1000, chunk_overlap=100).create_documents([text_data])
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    vectorstore = FAISS.from_documents(documents, embeddings)
    model = ChatGoogleGenerativeAI(model="models/gemini-1.5-flash")

    # Prompt template for LangChain
    prompt_template = PromptTemplate(
        input_variables=["context", "question"],
        template="""
You are a cricket statistics assistant. Use the following context to answer the user's question.
If the answer is not available in the data, do not make up anything.

Context:
{context}

Question:
{question}
"""
    )

    qa_chain = RetrievalQA.from_chain_type(
        llm=model,
        retriever=vectorstore.as_retriever(),
        return_source_documents=False,
        chain_type_kwargs={"prompt": prompt_template}
    )

# Routes
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json()
    query = data.get("question", "").strip()

    if not query:
        return jsonify({"answer": "Please ask a valid question."})

    corrected = query  # Removed TextBlob autocorrection
    print("🔍 Original Query:", corrected)

    try:
        # First try Gemini + SQL
        if qa_chain:
            answer = qa_chain.run(corrected)
            if answer and len(answer.strip()) > 10:
                cleaned_answer = re.sub(r'\*+', '', answer).strip()
                return jsonify({"answer": cleaned_answer})

        # Fallback to Wikipedia
        summary = wikipedia.summary(corrected, sentences=2)
        return jsonify({"answer": summary})

    except Exception as e:
        print("❌ Error:", e)
        return jsonify({"answer": "Could not find answer in database or Wikipedia."})

# Run
if __name__ == "__main__":
    print("🚀 App running at http://127.0.0.1:5000")
    app.run(debug=True)
