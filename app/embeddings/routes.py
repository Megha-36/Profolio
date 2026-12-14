import os
from flask import Blueprint, jsonify
from app.services.rag_service import status as rag_index_status, build_index, _get_index, extract_text

embeddings_bp = Blueprint('embeddings', __name__)

DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "documents")

@embeddings_bp.route('/index', methods=['POST'])
def rebuild_rag_index():
    try:
        docs = []
        skipped = []
        for root, _dirs, files in os.walk(DOCS_DIR):
            for name in sorted(files):
                path = os.path.join(root, name)
                ext = os.path.splitext(name)[1].lower()
                try:
                    text = extract_text(path, ext) or ""
                except Exception:
                    text = ""
                text = text.strip()
                if text:
                    docs.append({
                        "source": os.path.relpath(path, DOCS_DIR),
                        "text": text,
                    })
                else:
                    skipped.append(os.path.relpath(path, DOCS_DIR))
        result = build_index(docs, DOCS_DIR)
        if skipped:
            result['skipped'] = skipped
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
    return jsonify(result)

@embeddings_bp.route('/status')
def rag_status():
    return jsonify(rag_index_status())

@embeddings_bp.route('/db')
def rag_db():
    try:
        status = rag_index_status()
        if not status.get("indexed"):
            if status.get("error"):
                return jsonify({"error": status["error"], "indexed": False, "chunks": 0, "rows": []})
            return jsonify({"indexed": False, "chunks": 0, "rows": []})

        index = _get_index()
        count = status.get("chunks", 0) or 0
        MAX_DB_ROWS = 200
        max_rows = min(count, MAX_DB_ROWS)
        ids = [f"chunk-{i}" for i in range(max_rows)]
        rows = []

        for i in range(0, len(ids), 1000):
            batch_ids = ids[i : i + 1000]
            batch = index.fetch(ids=batch_ids)
            for iid in batch_ids:
                if iid in batch["vectors"]:
                    record = batch["vectors"][iid]
                    meta = record.get("metadata") or {}
                    text = meta.get("text", "")
                    rows.append({
                        "id": iid,
                        "source": meta.get("source", ""),
                        "preview": " ".join(text.split()[:20]),
                        "words": len(text.split()),
                        "text": text,
                    })

        return jsonify({"indexed": True, "chunks": count, "limit": MAX_DB_ROWS, "rows": rows})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
