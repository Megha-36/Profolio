import json
import rag

status = rag.status()
print(json.dumps({'status': status}, ensure_ascii=False))
index = rag._get_index()
count = status.get('chunks', 0)
max_rows = min(count, 10)
ids = [f"chunk-{i}" for i in range(max_rows)]
d = index.fetch(ids=ids)
rows = []
for iid in ids:
    if iid in d['vectors']:
        rec = d['vectors'][iid]
        meta = rec.get('metadata') or {}
        text = meta.get('text', '')
        rows.append({
            'id': iid,
            'source': meta.get('source', ''),
            'words': len(text.split()),
            'preview': ' '.join(text.split()[:60]),
        })
print(json.dumps({'rows': rows}, ensure_ascii=False, indent=2))
