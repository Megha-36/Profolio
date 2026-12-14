import json
import os
import re
import time
from datetime import datetime

from flask import Flask, render_template, request, jsonify

from chat import ask, MODEL
from rag import build_index, status as rag_index_status, DOCS_DIR, SUPPORTED_EXTS
import rag

app = Flask(__name__)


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


CHAT_HISTORY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat_history.json")
MAX_HISTORY_ENTRIES = 100
MAX_DB_ROWS = 200


def _load_chat_history():
    if not os.path.exists(CHAT_HISTORY_PATH):
        return []
    try:
        with open(CHAT_HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save_chat_history(history):
    with open(CHAT_HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def _append_chat_history(user_message, bot_reply):
    history = _load_chat_history()
    entry = {
        "id": int(time.time() * 1000),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "user": user_message,
        "bot": bot_reply,
        "model": MODEL,
    }
    history.insert(0, entry)
    history = history[:MAX_HISTORY_ENTRIES]
    _save_chat_history(history)
    return history


@app.route("/upload", methods=["POST"])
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
        result.update(build_index())
    except Exception as exc:
        result["index_error"] = str(exc)

    return jsonify(result)


@app.route("/")
def index():
    return render_template("index.html", model=MODEL)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    history = data.get("history") or []

    if not message:
        return jsonify({"error": "Message is required."}), 400

    try:
        reply, request_payload, response_data = ask(message, history=history)
        _append_chat_history(message, reply)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify({"reply": reply, "request_json": request_payload, "response_json": response_data})


@app.route("/rag/index", methods=["POST"])
def rebuild_rag_index():
    try:
        result = build_index()
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
    return jsonify(result)


@app.route("/rag/status")
def rag_status():
    return jsonify(rag_index_status())


@app.route("/history")
def history():
    return jsonify(_load_chat_history())


@app.route("/history/clear", methods=["POST"])
def clear_history():
    _save_chat_history([])
    return jsonify({"cleared": True})


@app.route("/rag/db")
def rag_db():
    try:
        status = rag_index_status()
        if not status.get("indexed"):
            if status.get("error"):
                return jsonify({"error": status["error"], "indexed": False, "chunks": 0, "rows": []})
            return jsonify({"indexed": False, "chunks": 0, "rows": []})

        index = rag._get_index()
        count = status.get("chunks", 0) or 0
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
                    rows.append(
                        {
                            "id": iid,
                            "source": meta.get("source", ""),
                            "preview": " ".join(text.split()[:20]),
                            "words": len(text.split()),
                            "text": text,
                        }
                    )

        return jsonify({"indexed": True, "chunks": count, "limit": MAX_DB_ROWS, "rows": rows})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7070, debug=True)
