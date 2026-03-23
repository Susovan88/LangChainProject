from flask import Flask, request, jsonify, render_template
import os

from helpers.pdf_loader import load_pdf
from helpers.text_splitter import split_text
from helpers.embeddings import get_embeddings

from services.gemini_service import get_llm
from services.rag_pipeline import get_rag_chain

from langchain_pinecone import PineconeVectorStore
from config import INDEX_NAME

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize
embeddings = get_embeddings()
llm = get_llm()
rag_chain, vectorstore = get_rag_chain(llm)


@app.route("/")
def home():
    return render_template("chat.html")


# 📄 Upload PDF → store in Pinecone
@app.route("/upload", methods=["POST"])
def upload_pdf():
    file = request.files["file"]

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)

    docs = load_pdf(file_path)
    chunks = split_text(docs)

    PineconeVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings,
        index_name=INDEX_NAME
    )

    return jsonify({"message": "PDF uploaded & indexed successfully"})


# 💬 Ask question
@app.route("/ask", methods=["POST"])
def ask():
    data = request.json
    query = data.get("question")

    response = rag_chain.invoke({"input": query})

    return jsonify({
        "question": query,
        "answer": response["answer"]
    })


# 🔹 Old chat UI support
@app.route("/get", methods=["POST"])
def chat():
    msg = request.form["msg"]

    response = rag_chain.invoke({"input": msg})

    return str(response["answer"])


if __name__ == "__main__":
    app.run(debug=True, port=8080)