import os
import re

from google import genai

MODEL = "gemini-3.5-flash-lite"

STOPWORDS = {
    "the", "and", "for", "what", "does", "say", "that", "this", "with", "are",
    "from", "under", "rule", "rules", "how", "which", "shall", "any", "may",
    "is", "of", "to", "in", "a", "an", "on", "be", "or", "by", "it", "as",
}


def chunk_text(c: dict) -> str:
    if c.get("text"):
        return c["text"]
    if c.get("paragraphs"):
        return "\n".join(c["paragraphs"])
    if c.get("table"):
        rows = c["table"].get("rows", [])
        return "\n".join(" | ".join(str(v) for v in r.values()) for r in rows)
    return ""


def _tokens(s: str) -> set[str]:
    return {
        w for w in re.findall(r"[a-z0-9]+", s.lower())
        if len(w) > 2 and w not in STOPWORDS
    }


def search_verified(chunks: list[dict], question: str, k: int = 3) -> list[dict]:
    q = _tokens(question)
    scored = []
    for c in chunks:
        if c.get("verified_against_gazette") is not True:
            continue
        hay = _tokens(f"{c.get('id', '')} {c.get('heading', '')} {chunk_text(c)}")
        score = len(q & hay)
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:k]]


def _ask_gemini(context: str, question: str) -> str:
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    prompt = (
        "You answer questions about the Legal Metrology (Packaged Commodities) Rules, 2011. "
        "Use ONLY the rule texts given below. If the texts do not answer the question, say so. "
        "Do not add facts from outside the texts. Mention the rule id you used.\n\n"
        f"{context}\n\n"
        f"Question: {question}"
    )
    resp = client.models.generate_content(model=MODEL, contents=prompt)
    return resp.text.strip()


def answer_from_rule(chunk: dict, question: str) -> str:
    return _ask_gemini(f"Rule id: {chunk['id']}\nRule text:\n{chunk_text(chunk)}", question)


def answer_from_chunks(chunks: list[dict], question: str) -> str:
    context = "\n\n".join(f"[{c['id']}]\n{chunk_text(c)}" for c in chunks)
    return _ask_gemini(context, question)