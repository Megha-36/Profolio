import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pinecone import Pinecone

import rag


def _client():
    if not rag.PINECONE_API_KEY:
        print("No PINECONE_API_KEY found. Add it to .env first.")
        sys.exit(1)
    return Pinecone(api_key=rag.PINECONE_API_KEY)


def _fetch_all(index, count):
    ids = [f"chunk-{i}" for i in range(count)]
    fetched = []
    for i in range(0, len(ids), 1000):
        batch = index.fetch(ids=ids[i : i + 1000])
        for iid, record in sorted(batch["vectors"].items()):
            fetched.append((iid, record))
    return fetched


def summary():
    try:
        status = rag.status()
    except RuntimeError as exc:
        print("Error:", exc)
        return

    if not status.get("indexed"):
        print(f"No vectors in Pinecone index '{rag.PINECONE_INDEX}' yet.")
        print("Build it first: python rag.py index")
        return

    index = rag._get_index()
    count = status["chunks"]

    client = _client()
    dimension = client.describe_index(rag.PINECONE_INDEX).get("dimension", 0)

    print(f"Index:    {rag.PINECONE_INDEX} (Pinecone serverless)")
    print(f"Chunks:   {count}")
    print(f"Dimension:{dimension}")
    print()
    print(f"{'ID':<10} {'Source':<22} {'Words':<6} Preview")
    print("-" * 84)
    for iid, record in _fetch_all(index, count):
        meta = record.get("metadata") or {}
        text = meta.get("text", "")
        preview = " ".join(text.split()[:12])
        print(f"{iid:<10} {meta.get('source', ''):<22} {len(text.split()):<6} {preview}...")


def show(chunk_id):
    try:
        status = rag.status()
        index = rag._get_index()
    except RuntimeError as exc:
        print("Error:", exc)
        return

    if not status.get("indexed"):
        print(f"No vectors in Pinecone index '{rag.PINECONE_INDEX}' yet.")
        return

    fetched = index.fetch(ids=[chunk_id])
    if chunk_id not in fetched["vectors"]:
        print(f"No vector with id '{chunk_id}'. Try `python dbviewer/view_db.py` to list ids.")
        return

    record = fetched["vectors"][chunk_id]
    meta = record.get("metadata") or {}
    text = meta.get("text", "")
    print(f"ID: {chunk_id}")
    print(f"Source: {meta.get('source', '')}")
    print(f"Words: {len(text.split())}")
    print("-" * 40)
    print(text)


def search(query, top_k):
    results = rag.retrieve(query, top_k=top_k)
    if not results:
        print("No results found.")
        return

    for i, result in enumerate(results, 1):
        print(f"{i}. [{result['source']}] score={result['score']}")
        print("   " + " ".join(result["text"].split()[:40]) + "...")
        print()


def dump(out_path=None):
    try:
        status = rag.status()
        index = rag._get_index()
    except RuntimeError as exc:
        print("Error:", exc)
        return

    if not status.get("indexed"):
        print(f"No vectors in Pinecone index '{rag.PINECONE_INDEX}' yet.")
        return

    if out_path is None:
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db_dump.json")

    records = []
    for iid, record in _fetch_all(index, status["chunks"]):
        meta = record.get("metadata") or {}
        records.append(
            {
                "id": iid,
                "source": meta.get("source"),
                "text": meta.get("text", ""),
                "embedding": record.get("values", []),
            }
        )

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {"index": rag.PINECONE_INDEX, "count": len(records), "records": records},
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"Saved full database dump to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Browse the Pinecone RAG index.")
    parser.add_argument("command", nargs="?", default="list", help="list | show | search | dump")
    parser.add_argument("value", nargs="*", help="chunk id for 'show', or query words for 'search'")
    parser.add_argument("-k", "--top-k", type=int, default=5, help="results for 'search' (default 5)")
    parser.add_argument("-o", "--out", help="output file for 'dump'")
    args = parser.parse_args()

    if args.command == "list":
        summary()
    elif args.command == "show":
        if not args.value:
            print("Usage: python dbviewer/view_db.py show <chunk-id>")
            return
        show(args.value[0])
    elif args.command == "search":
        if not args.value:
            print("Usage: python dbviewer/view_db.py search <query words...>")
            return
        search(" ".join(args.value), args.top_k)
    elif args.command == "dump":
        dump(args.out)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
