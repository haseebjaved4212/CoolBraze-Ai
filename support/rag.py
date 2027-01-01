"""Retrieval-Augmented Generation (RAG) document indexing and search module.

Extracts text from company PDFs in ``support/documents/``, splits it into
character-bounded chunks, stores embeddings in a persistent ChromaDB collection
(``coolbreeze_docs``), and retrieves the top matching chunks for agent queries.
"""

import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
import os
from pypdf import PdfReader



# Initialize persistent ChromaDB client stored locally under ./chroma_db.
client = chromadb.PersistentClient(path="./chroma_db")

# Default sentence-transformer embedding function downloaded on first use.
embedding_fn = DefaultEmbeddingFunction()

# Get or create the vector collection (analogous to a database table).
collection = client.get_or_create_collection(
    name="coolbreeze_docs",
    embedding_function=embedding_fn
)


def chunk_text(text, chunk_size=500):
    """Split text into word-aligned chunks up to roughly ``chunk_size`` characters.

    Args:
        text: Raw document text to split.
        chunk_size: Approximate maximum character length per chunk.

    Returns:
        list[str]: Sequence of whitespace-joined text chunks.
    """
    # current_chunk = [I willl earn python] --> I will learn python
    words = text.split()
    chunks = []
    current_chunk = []
    current_size = 0

    for word in words:
        current_chunk.append(word)
        current_size += len(word) + 1

        if current_size >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_size = 0

    # Flush any remaining trailing words into the final chunk.
    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks
        

def load_documents():
    """Index all PDF files in ``support/documents/`` into the ChromaDB collection.

    Extracts text page by page with ``pypdf``, chunks each document, and adds
    chunks using ``"<filename>_<index>"`` IDs. Intended to be run once from
    ``python manage.py shell`` after setup or when policy PDFs change.
    """
    docs_path = "support/documents/"

    documents = []
    ids = []

    for filename in os.listdir(docs_path):
        if filename.endswith(".pdf"):
            # filepath: support/documents/refund_policy.pdf
            filepath = os.path.join(docs_path, filename)
            reader = PdfReader(filepath)
            
            raw_text = ""
            for page in reader.pages:
                raw_text += page.extract_text()

            chunks = chunk_text(raw_text, chunk_size=500)

            for i, chunk in enumerate(chunks):
                documents.append(chunk)
                ids.append(f"{filename}_{i}")

    if documents:
        collection.add(documents=documents, ids=ids)

    print(f"Loaded {len(documents)} chunks into ChromaDB")
    
        

def search_knowledge_base(query):
    """Query ChromaDB for the top 3 policy/FAQ chunks matching ``query``.

    Args:
        query: Natural-language search query from the AI support agent.

    Returns:
        str: Matching chunks separated by blank lines, or a fallback message
        if no relevant documents were found.
    """
    results = collection.query(query_texts=[query], n_results=3)
    print("DEBUG RESULTS:", results["documents"])
    if not results["documents"][0]:
        return "No relevant information found in company documents."
    
    matched_chunks = results["documents"][0]
    return "\n\n".join(matched_chunks)


"""
matched_chunks = [
    "Refund requests must be submitted within 30 days of delivery.",
    "Approved refunds are processed within 7 to 10 business days.",
    "Products purchased during sales are eligible for exchange only."
]


Refund requests must be submitted within 30 days of delivery.

Approved refunds are processed within 7 to 10 business days.

Products purchased during sales are eligible for exchange only.

"""