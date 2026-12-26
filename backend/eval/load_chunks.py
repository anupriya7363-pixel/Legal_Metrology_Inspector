import json

def load_verified_chunks(path="backend/data/rules_chunks.json"):
    d = json.load(open(path, encoding="utf-8"))
    chunks = []
    for c in d["chunks"]:
        if c.get("verified_against_gazette") is not True:
            continue
        parts = []
        if c.get("text"):
            parts.append(c["text"])
        if c.get("paragraphs"):
            parts.append("\n".join(c["paragraphs"]))
        if c.get("table"):
            rows = c["table"].get("rows", [])
            parts.append("\n".join(" | ".join(str(v) for v in r.values()) for r in rows))
        if c.get("amendments"):
            parts.append("\n".join(f"{a.get('notification', '')}: {a.get('change', '')}" for a in c["amendments"]))
        chunks.append({"id": c["id"], "heading": c.get("heading", ""), "text": "\n".join(parts)})
    return chunks

if __name__ == "__main__":
    chunks = load_verified_chunks()
    print("Verified chunks:", len(chunks))
    empty = [c["id"] for c in chunks if not c["text"].strip()]
    print("Empty chunks:", len(empty), empty)