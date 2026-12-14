from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 720
bg = (255, 255, 255)
box_fill = (245, 245, 255)
box_outline = (40, 40, 90)
text_color = (10, 10, 10)

img = Image.new("RGB", (W, H), bg)
draw = ImageDraw.Draw(img)

try:
    font = ImageFont.truetype("arial.ttf", 14)
    header_font = ImageFont.truetype("arialbd.ttf", 16)
except Exception:
    font = ImageFont.load_default()
    header_font = ImageFont.load_default()

def box(x, y, w, h, title, lines):
    draw.rectangle([x, y, x + w, y + h], fill=box_fill, outline=box_outline, width=2)
    draw.text((x + 8, y + 6), title, fill=box_outline, font=header_font)
    ty = y + 30
    for ln in lines:
        draw.text((x + 8, ty), ln, fill=text_color, font=font)
        ty += 18
    return (x + w // 2, y + h // 2)

# Draw title
draw.text((20, 12), "ER Diagram — bnmprompt (logical view)", fill=(0, 0, 0), font=header_font)

# Boxes positions
doc_pos = (60, 80)
chunks_pos = (420, 80)
embed_pos = (780, 80)
chat_pos = (240, 340)

doc_center = box(doc_pos[0], doc_pos[1], 300, 180, "DOCUMENTS", [
    "id INTEGER PK",
    "source TEXT (filename)",
    "path TEXT",
    "created_at TEXT",
])

chunks_center = box(chunks_pos[0], chunks_pos[1], 300, 220, "CHUNKS", [
    "id TEXT PK (chunk-0)",
    "document_id INTEGER FK",
    "position INTEGER",
    "words INTEGER",
    "text TEXT",
])

embed_center = box(embed_pos[0], embed_pos[1], 300, 160, "EMBEDDINGS", [
    "chunk_id TEXT FK",
    "store_name TEXT",
    "vector_json TEXT",
])

chat_center = box(chat_pos[0], chat_pos[1], 300, 140, "CHAT_HISTORY", [
    "id BIGINT PK",
    "timestamp TEXT",
    "user TEXT",
    "bot TEXT",
    "model TEXT",
])

def arrow(a, b):
    draw.line([a, b], fill=(60, 60, 60), width=3)
    # small arrowhead
    ax, ay = a
    bx, by = b
    import math
    ang = math.atan2(by - ay, bx - ax)
    l = 12
    p1 = (bx - l * math.cos(ang - 0.3), by - l * math.sin(ang - 0.3))
    p2 = (bx - l * math.cos(ang + 0.3), by - l * math.sin(ang + 0.3))
    draw.polygon([b, p1, p2], fill=(60, 60, 60))

# Draw relations
arrow((doc_center[0] + 120, doc_center[1]), (chunks_center[0] - 120, chunks_center[1]))
draw.text(((doc_center[0] + chunks_center[0]) // 2 - 40, doc_center[1] - 20), "contains", fill=(80,80,80), font=font)

arrow((chunks_center[0] + 120, chunks_center[1]), (embed_center[0] - 120, embed_center[1]))
draw.text(((chunks_center[0] + embed_center[0]) // 2 - 40, chunks_center[1] - 20), "has", fill=(80,80,80), font=font)

# Note for chat history
draw.text((24, H - 40), "Note: Embeddings are stored in Pinecone/Chroma; this diagram is a logical mapping.", fill=(50,50,50), font=font)

import os
out_path = os.path.join("docs", "ER_diagram.png")
os.makedirs(os.path.dirname(out_path), exist_ok=True)
img.save(out_path)
print(f"Saved: {out_path}")
