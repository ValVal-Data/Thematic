import logging as lg

import chromadb as cd
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from ollama import Client

log = lg.getLogger(__name__)

model = "embeddinggemma"

clientOl = Client(host="http://ollama:11434")

client = cd.Client()
collection = client.create_collection(name="readme")


def make_ragdb() -> None:
    """
    Create RAG database

    Returns:
        None
    """
    # Read file
    with open("documents/README.md") as f:
        content = f.read()
    # Header chunk
    headers = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]
    md_splitter = MarkdownHeaderTextSplitter(headers)
    texts = md_splitter.split_text(content)
    # Fixed length chunk
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=250, chunk_overlap=30)
    splits = text_splitter.split_documents(texts)
    # Embedding
    em = clientOl.embed(model=model, input=[x.page_content for x in splits])
    # DB creation
    collection.add(
        ids=[f"id{x + 1}" for x in range(len(em["embeddings"]))],
        embeddings=em["embeddings"],
        documents=[x.page_content for x in splits],
        metadatas=[x.metadata for x in splits],
    )
    lg.info("RAG database created")


def rag(prompt: str) -> dict:
    """
    Do a RAG search

    Parameters:
        prompt (str): search prompt

    Returns:
        result (dict)
    """
    # Embed prompt
    em = clientOl.embed(model=model, input=prompt)
    # Query
    res = collection.query(
        query_embeddings=em["embeddings"], include=["documents", "metadatas", "distances"]
    )
    return dict(res)
