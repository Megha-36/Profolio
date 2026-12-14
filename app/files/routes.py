import os
import re
from flask import Blueprint, jsonify, request
from app.services.rag_service import build_index

files_bp = Blueprint('files', __name__)

DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "documents")
SUPPORTED_EXTS = {".txt", ".md", ".rst", ".html", ".htm", ".json", ".csv", ".pdf", ".docx", ".xlsx"}

def _safe_filename(filename):
    name = os.path.basename(filename.replace("\\", "/"))
    name = re.sub(r"[^\w.\-]+", "_", name, flags=re.UNICODE).strip("._ ")
    return name or "upload"

def _unique_path(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 1
    while os.path.exists(f"{base} ({i}){ext}"):
        i += 1
    return f"{base} ({i}){ext}"


@files_bp.route('/upload', methods=['POST'])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request."}), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({"error": "No file selected."}), 400

    dest = _unique_path(os.path.join(DOCS_DIR, _safe_filename(file.filename)))
    os.makedirs(DOCS_DIR, exist_ok=True)
    file.save(dest)

    result = {
        "saved": os.path.basename(dest),
        "path": os.path.relpath(dest, DOCS_DIR),
        "indexed": False,
    }

    ext = os.path.splitext(dest)[1].lower()
    if ext not in SUPPORTED_EXTS:
        result["note"] = (
            f"{os.path.basename(dest)} was saved to documents/ but is not a "
            "text-based format, so it cannot be added to the RAG index."
        )

    try:
        from app.services.rag_service import extract_text
        docs = []
        path = dest
        ext = os.path.splitext(path)[1].lower()
        text = extract_text(path, ext) or ""
        text = text.strip()
        if text:
            docs.append({
                "source": os.path.relpath(path, DOCS_DIR),
                "text": text,
            })
            result.update(build_index(docs, DOCS_DIR))
    except Exception as exc:
        result["index_error"] = str(exc)

    return jsonify(result)
