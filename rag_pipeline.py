"""rag_pipeline.py - a standalone RAG pipeline tutorial program.

Shows, step by step, how to:
  1. Load documents from a folder
  2. Split them into chunks
  3. Embed each chunk with OpenRouter
  4. Store the embeddings in a ChromaDB vector database
  5. Query that database to retrieve the most relevant chunks

Usage (from the project root):
  python rag_pipeline.py index                  # chunk + embed + store
  python rag_pipeline.py status                 # show what's in the database
  python rag_pipeline.py export                 # dump stored chunks to readable files
  python rag_pipeline.py search "what is ACID?" # find relevant chunks
  python rag_pipeline.py ask  "what is ACID?"   # retrieve + answer with Llama
"""

import argparse
import json
import os
import re
import ssl
import sys
import urllib.request

import certifi
import chromadb
from chromadb.config import Settings

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
EMBEDDING_MODEL = "openai/text-embedding-3-small"
EMBEDDING_URL = "https://openrouter.ai/api/v1/embeddings"
CHAT_MODEL = "meta-llama/llama-3.3-70b-instruct"
CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "documents")
DB_PATH = os.path.join(BASE_DIR, "rag_pipeline_chroma")
READABLE_DIR = os.path.join(DB_PATH, "readable")
COLLECTION = "documents"

CHUNK_SIZE = 500        # words per chunk
CHUNK_OVERLAP = 50      # overlapping words between chunks
TOP_K = 4               # number of chunks retrieved per query

SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def load_env(path=".env"):
    """Read KEY=VALUE lines from the .env file into environment variables."""
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env(os.path.join(BASE_DIR, ".env"))
API_KEY = os.environ.get("OPENROUTER_API_KEY")


# ---------------------------------------------------------------------------
# Step 1: load documents from the folder
# ---------------------------------------------------------------------------
def load_documents():
    """Read every readable text file in DOCS_DIR and return [{"source", "text"}]."""
    if not os.path.isdir(DOCS_DIR):
        return []
    docs = []
    for name in sorted(os.listdir(DOCS_DIR)):
        path = os.path.join(DOCS_DIR, name)
        if not os.path.isfile(path) or os.path.splitext(name)[1].lower() not in {
            ".txt", ".md", ".rst", ".html", ".htm", ".json", ".csv",
        }:
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read().strip()
        if text:
            docs.append({"source": name, "text": text})
    return docs


# ---------------------------------------------------------------------------
# Step 2: chunking - split long text into smaller overlapping pieces
# ---------------------------------------------------------------------------
def chunk_text(text, source):
    """Split text into windows of CHUNK_SIZE words with CHUNK_OVERLAP overlap."""
    words = re.findall(r"\S+", text)
    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP
    for start in range(0, len(words), step):
        window = words[start : start + CHUNK_SIZE]
        chunks.append({"source": source, "text": " ".join(window)})
    return chunks


# ---------------------------------------------------------------------------
# Step 3: embedding - turn each chunk into a list of 1536 numbers
# ---------------------------------------------------------------------------
def embed_texts(texts):
    """Call the OpenRouter embeddings API and return a list of vectors."""
    if not API_KEY:
        raise RuntimeError("Set OPENROUTER_API_KEY in .env first.")

    vectors = []
    for batch_start in range(0, len(texts), 64):
        batch = texts[batch_start : batch_start + 64]
        payload = json.dumps({"model": EMBEDDING_MODEL, "input": batch}).encode("utf-8")
        req = urllib.request.Request(
            EMBEDDING_URL,
            data=payload,
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, context=SSL_CONTEXT, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for item in sorted(data["data"], key=lambda d: d["index"]):
            vectors.append(item["embedding"])
    return vectors


# ---------------------------------------------------------------------------
# Step 4: the vector database - ChromaDB store
# ---------------------------------------------------------------------------
def get_collection(create=False):
    """Open the ChromaDB database. Returns None if it doesn't exist yet."""
    client = chromadb.PersistentClient(path=DB_PATH, settings=Settings(anonymized_telemetry=False))
    try:
        return client.get_collection(COLLECTION)
    except Exception:
        if not create:
            return None
        return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def build_index():
    """Full pipeline: load -> chunk -> embed -> store."""
    docs = load_documents()
    if not docs:
        raise RuntimeError(f"No documents found in {DOCS_DIR}.")

    chunks = []
    for doc in docs:
        chunks.extend(chunk_text(doc["text"], doc["source"]))

    texts = [c["text"] for c in chunks]
    print(f"Loaded {len(docs)} document(s), split into {len(chunks)} chunk(s).")
    print(f"Embedding {len(texts)} chunk(s) with {EMBEDDING_MODEL} ...")
    vectors = embed_texts(texts)

    collection = get_collection(create=True)
    collection.upsert(
        ids=[f"chunk-{i}" for i in range(len(chunks))],
        embeddings=vectors,
        documents=texts,
        metadatas=[{"source": c["source"]} for c in chunks],
    )
    write_readable(chunks)
    print(f"Stored {len(chunks)} chunks + vectors in ChromaDB at {DB_PATH}.")


def write_readable(chunks):
    """Write every chunk to human-readable files (JSON + txt) next to the store."""
    os.makedirs(READABLE_DIR, exist_ok=True)

    records = []
    for i, chunk in enumerate(chunks):
        records.append(
            {
                "id": f"chunk-{i}",
                "source": chunk["source"],
                "words": len(chunk["text"].split()),
                "text": chunk["text"],
            }
        )

    with open(
        os.path.join(READABLE_DIR, "chunks.json"),
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    lines = []
    for record in records:
        lines.append(
            f"========== {record['id']} | source: {record['source']} "
            f"| words: {record['words']} =========="
        )
        lines.append(record["text"])
        lines.append("")
    with open(
        os.path.join(READABLE_DIR, "chunks.txt"),
        "w",
        encoding="utf-8",
    ) as f:
        f.write("\n".join(lines))

    return os.path.join(READABLE_DIR, "chunks.txt")


def export():
    """Dump whatever is currently stored in ChromaDB to readable files."""
    collection = get_collection()
    if collection is None or collection.count() == 0:
        print(f"Database is empty at {DB_PATH}. Run: python rag_pipeline.py index")
        return

    data = collection.get(include=["documents", "metadatas"])
    chunks = [
        {"source": (m or {}).get("source", ""), "text": d or ""}
        for d, m in zip(data["documents"], data["metadatas"])
    ]
    path = write_readable(chunks)
    print(f"Exported {len(chunks)} chunks to {path}")


# ---------------------------------------------------------------------------
# Step 5: using the vector database - search by similarity
# ---------------------------------------------------------------------------
def search(query, top_k=TOP_K):
    """Embed the query and return the top_k closest chunks from ChromaDB."""
    collection = get_collection()
    if collection is None or collection.count() == 0:
        print("Database is empty. Run: python rag_pipeline.py index")
        return []

    query_vector = embed_texts([query])[0]
    # Fetch extra candidates, then re-rank with a keyword boost below.
    n = min(max(top_k * 8, top_k + 1), collection.count())
    result = collection.query(
        query_embeddings=[query_vector],
        n_results=n,
        include=["documents", "metadatas", "distances"],
    )

    # Hybrid scoring: semantic similarity (Chroma) + exact keyword overlap.
    query_terms = _query_terms(query)
    rows = []
    for text, meta, distance in zip(
        result["documents"][0], result["metadatas"][0], result["distances"][0]
    ):
        semantic = 1.0 - distance
        lexical = _lexical_score(query_terms, text)
        score = semantic + 0.5 * lexical
        rows.append({"text": text, "source": meta.get("source"), "score": score})

    rows.sort(key=lambda r: r["score"], reverse=True)
    rows = rows[:top_k]

    for row in rows:
        print(f"[{row['source']}] similarity={row['score']:.3f}")
        print(f"  {row['text'][:150]}...")
    return rows


STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "of", "for", "with", "in", "on",
    "at", "to", "is", "are", "was", "were", "be", "been", "it", "its",
    "what", "why", "how", "when", "where", "which", "who", "explain",
    "does", "do", "name", "list", "tell", "give", "me", "about",
}


def _query_terms(query):
    return {
        word for word in re.findall(r"[a-z0-9]+", query.lower())
        if len(word) > 2 and word not in STOPWORDS
    }


def _lexical_score(query_terms, text):
    if not query_terms:
        return 0.0
    chunk_terms = set(re.findall(r"[a-z0-9]+", text.lower()))
    if not chunk_terms:
        return 0.0
    matches = sum(1 for term in query_terms if term in chunk_terms)
    return matches / len(query_terms)


def ask_llm(query, top_k=TOP_K):
    """Use the retrieved chunks as context and ask Llama to answer."""
    rows = search(query, top_k=top_k)
    if not rows:
        return

    context = "\n\n".join(f"[Source: {r['source']}]\n{r['text']}" for r in rows)
    messages = [
        {
            "role": "system",
            "content": "Use the provided context to answer accurately when relevant. If it does not answer the question, answer from your own knowledge.\n\n" + context,
        },
        {"role": "user", "content": query},
    ]

    payload = json.dumps({"model": CHAT_MODEL, "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        CHAT_URL,
        data=payload,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, context=SSL_CONTEXT, timeout=120) as resp:
        response = json.loads(resp.read().decode("utf-8"))
    print("\nAnswer:", response["choices"][0]["message"]["content"])


def status():
    """Print what is currently stored in the vector database."""
    collection = get_collection()
    if collection is None:
        print(f"No database yet at {DB_PATH}. Run: python rag_pipeline.py index")
        return
    data = collection.get(include=["metadatas"])
    sources = sorted({m.get("source") for m in data["metadatas"]})
    print(f"Database: {DB_PATH}")
    print(f"Chunks:   {len(data['ids'])}")
    print(f"Sources:  {', '.join(sources)}")


def main():
    global DB_PATH, READABLE_DIR
    parser = argparse.ArgumentParser(description="Standalone RAG pipeline demo.")
    parser.add_argument("command", help="index | status | export | search | ask")
    parser.add_argument("query", nargs="*", help="query words (for search/ask)")
    parser.add_argument("-k", "--top-k", type=int, default=TOP_K, help="chunks to retrieve")
    parser.add_argument(
        "-db", "--db-path",
        help="ChromaDB folder to use (defaults to rag_pipeline_chroma)",
    )
    args = parser.parse_args()

    if args.db_path:
        DB_PATH = os.path.abspath(args.db_path)
        READABLE_DIR = os.path.join(DB_PATH, "readable")

    if args.command == "index":
        build_index()
    elif args.command == "status":
        status()
    elif args.command == "export":
        export()
    elif args.command == "search":
        if not args.query:
            parser.error("search needs a query, e.g. search \"what is ACID?\"")
        search(" ".join(args.query), args.top_k)
    elif args.command == "ask":
        if not args.query:
            parser.error("ask needs a query, e.g. ask \"what is ACID?\"")
        ask_llm(" ".join(args.query), args.top_k)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
