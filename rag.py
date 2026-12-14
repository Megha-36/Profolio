import json
import os
import re
import time
import urllib.request

from pinecone import Pinecone, ServerlessSpec

from chat import API_KEY, SSL_CONTEXT

EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "openai/text-embedding-3-small")
EMBEDDING_URL = "https://openrouter.ai/api/v1/embeddings"

PINECONE_API_KEY = os.environ.get("PINECONE_API_KEY")
PINECONE_INDEX = os.environ.get("PINECONE_INDEX", "bnmprompt")
PINECONE_CLOUD = os.environ.get("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.environ.get("PINECONE_REGION", "us-east-1")
PINECONE_DIMENSION = 1536  # must match text-embedding-3-small

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "documents")
READABLE_DIR = os.path.join(BASE_DIR, "rag_chroma", "readable")

TOP_K = 4
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
BATCH_SIZE = 64
UPSERT_BATCH = 100
RERANK_MULTIPLIER = 8
LEXICAL_WEIGHT = 0.5
READABLE_EXTS = {".txt", ".md", ".rst", ".html", ".htm", ".json", ".csv"}
SUPPORTED_EXTS = READABLE_EXTS | {".pdf", ".docx", ".xlsx"}
STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "of", "for", "with", "in", "on",
    "at", "to", "is", "are", "was", "were", "be", "been", "it", "its",
    "what", "why", "how", "when", "where", "which", "who", "explain",
    "does", "do", "name", "list", "tell", "give", "me", "about",
}

_cache = {"index": None}


def build_index():
    docs, skipped = _read_documents()
    if not docs:
        raise RuntimeError(
            f"No readable documents found in {DOCS_DIR}. "
            f"Add .txt/.md/.rst/.html/.json/.csv/.pdf/.docx/.xlsx files first."
        )

    chunks = []
    for doc in docs:
        chunks.extend(_chunk_text(doc["text"], doc["source"]))

    write_readable(chunks)

    vectors = _embed_texts([c["text"] for c in chunks])

    index = _get_index()

    vectors_to_upsert = []
    for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
        vectors_to_upsert.append(
            (f"chunk-{i}", vector, {"source": chunk["source"], "text": chunk["text"]})
        )
        if len(vectors_to_upsert) == UPSERT_BATCH:
            index.upsert(vectors=vectors_to_upsert)
            vectors_to_upsert = []
    if vectors_to_upsert:
        index.upsert(vectors=vectors_to_upsert)

    result = {
        "indexed": True,
        "documents": len(docs),
        "chunks": len(chunks),
        "index": PINECONE_INDEX,
    }
    if skipped:
        result["skipped"] = skipped
    return result


def status():
    try:
        index = _get_index()
    except RuntimeError as exc:
        return {
            "indexed": False,
            "chunks": 0,
            "error": str(exc),
            "index": PINECONE_INDEX,
        }

    stats = index.describe_index_stats()
    count = stats.get("total_vector_count", 0) or 0

    return {
        "indexed": count > 0,
        "chunks": count,
        "index": PINECONE_INDEX,
        "embedding_model": EMBEDDING_MODEL,
    }


def retrieve(query, top_k=TOP_K):
    index = _get_index()
    stats = index.describe_index_stats()
    if (stats.get("total_vector_count", 0) or 0) == 0:
        return []

    query_vector = _embed_texts([query])[0]
    n = min(top_k * RERANK_MULTIPLIER, 10000)

    result = index.query(
        vector=query_vector,
        top_k=n,
        include_metadata=True,
    )

    query_terms = _query_terms(query)
    scored = []
    for match in result.get("matches", []):
        semantic = match.get("score", 0.0)
        text = (match.get("metadata") or {}).get("text", "")
        source = (match.get("metadata") or {}).get("source", "")
        lexical = _lexical_score(query_terms, text)
        score = semantic + LEXICAL_WEIGHT * lexical
        scored.append((score, text, source))

    scored.sort(key=lambda item: item[0], reverse=True)

    return [
        {"text": text, "source": source, "score": round(score, 4)}
        for score, text, source in scored[:top_k]
    ]


def retrieve_context(query, top_k=TOP_K):
    results = retrieve(query, top_k=top_k)
    if not results:
        return None

    parts = [
        f"[Source {i}: {result['source']}]\n{result['text']}"
        for i, result in enumerate(results, 1)
    ]
    return "\n\n".join(parts)


def _get_index():
    if _cache["index"] is not None:
        return _cache["index"]

    if not PINECONE_API_KEY:
        raise RuntimeError("Please set the PINECONE_API_KEY environment variable.")

    client = Pinecone(api_key=PINECONE_API_KEY)

    if not client.has_index(PINECONE_INDEX):
        client.create_index(
            name=PINECONE_INDEX,
            dimension=PINECONE_DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(cloud=PINECONE_CLOUD, region=PINECONE_REGION),
        )

    for _ in range(60):
        description = client.describe_index(PINECONE_INDEX)
        if description.status.get("ready"):
            break
        time.sleep(2)

    _cache["index"] = client.Index(PINECONE_INDEX)
    return _cache["index"]


def _read_documents():
    if not os.path.isdir(DOCS_DIR):
        return [], []

    docs = []
    skipped = []
    for root, _dirs, files in os.walk(DOCS_DIR):
        for name in sorted(files):
            path = os.path.join(root, name)
            ext = os.path.splitext(name)[1].lower()
            try:
                text = _extract_text(path, ext) or ""
            except Exception:
                text = ""
            text = text.strip()
            if text:
                docs.append(
                    {
                        "source": os.path.relpath(path, DOCS_DIR),
                        "text": text,
                    }
                )
            else:
                skipped.append(os.path.relpath(path, DOCS_DIR))
    return docs, skipped


def _extract_text(path, ext):
    """Return the text of a file, or None if the format is unsupported/unreadable."""
    if ext in READABLE_EXTS:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    if ext == ".pdf":
        return _extract_pdf(path)
    if ext == ".docx":
        return _extract_docx(path)
    if ext == ".xlsx":
        return _extract_xlsx(path)
    return None


def _extract_pdf(path):
    from pypdf import PdfReader

    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_docx(path):
    try:
        import docx
    except ImportError:
        return None
    document = docx.Document(path)
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def _extract_xlsx(path):
    try:
        import openpyxl
    except ImportError:
        return None
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    lines = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            cells = [
                str(cell).strip()
                for cell in row
                if cell is not None and str(cell).strip()
            ]
            if cells:
                lines.append(" | ".join(cells))
    return "\n".join(lines)


def _chunk_text(text, source):
    words = re.findall(r"\S+", text)
    if not words:
        return []

    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP
    for start in range(0, len(words), step):
        window = words[start : start + CHUNK_SIZE]
        chunks.append({"source": source, "text": " ".join(window)})
    return chunks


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


def _embed_texts(texts):
    if not API_KEY:
        raise RuntimeError("Please set the OPENROUTER_API_KEY environment variable.")

    vectors = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        payload = {"model": EMBEDDING_MODEL, "input": batch}

        req = urllib.request.Request(
            EMBEDDING_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, context=SSL_CONTEXT, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        items = sorted(data["data"], key=lambda item: item["index"])
        vectors.extend([item["embedding"] for item in items])

    return vectors


def _query_terms(query):
    return {
        word
        for word in re.findall(r"[a-z0-9]+", query.lower())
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


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "index":
        print(json.dumps(build_index(), indent=2))
    else:
        print(json.dumps(status(), indent=2))
