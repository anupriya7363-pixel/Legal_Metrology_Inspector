import os
import re

from google import genai

MODEL = "gemini-3.5-flash-lite"

STOPWORDS = {
    "the", "and", "for", "what", "does", "say", "that", "this", "with", "are",
    "from", "under", "rule", "rules", "how", "which", "shall", "any", "may",
    "is", "of", "to", "in", "a", "an", "on", "be", "or", "by", "it", "as",
    "kya", "batao", "bataiye", "bata", "mein", "hai", "hain", "ki", "ke", "ka",
    "ko", "se", "kaise", "kitna", "kitne", "kaun", "kab", "kaha", "par", "wala",
    "zaroori", "likhna", "chahiye", "hona",
}

SYNONYMS = {
    "mrp": ["retail", "sale", "price"],
    "price": ["retail", "sale", "price"],
    "keemat": ["retail", "sale", "price"],
    "expiry": ["best", "before", "use", "month", "year"],
    "expire": ["best", "before", "use"],
    "date": ["month", "year", "manufacture", "packed"],
    "manufacture": ["manufacturer", "manufactured"],
    "manufacturer": ["manufacturer", "manufactured"],
    "importer": ["imported", "importer"],
    "import": ["imported", "importer"],
    "size": ["size", "standard", "pack"],
    "standard": ["standard", "pack", "quantity"],
    "weight": ["weight", "net"],
    "vazan": ["weight", "net"],
    "volume": ["volume", "litre", "ml"],
    "error": ["error", "deficiency", "permissible"],
    "tolerance": ["permissible", "error"],
    "sample": ["sample", "lot"],
    "lot": ["lot"],
    "dealer": ["dealer", "wholesale"],
    "wholesale": ["wholesale"],
    "dimension": ["dimensions", "length", "width"],
    "height": ["height", "numeral", "letters"],
    "font": ["height", "numeral", "letters"],
    "letter": ["letters", "height"],
    "veg": ["vegetarian", "non"],
    "vegetarian": ["vegetarian"],
    "dot": ["dot", "vegetarian"],
    "complaint": ["complaints", "consumer"],
    "consumer": ["consumer"],
    "packet": ["package"],
    "package": ["package"],
    "pack": ["package", "pre", "packed"],
    "packed": ["package", "pre", "packed"],
    "label": ["label"],
    "sticker": ["sticker"],
    "cosmetics": ["cosmetics", "toiletries"],
    "soap": ["soaps"],
    "lpg": ["liquefied", "petroleum", "gas"],
    "cylinder": ["cylinder"],
    "bidi": ["bidi", "incense", "sticks"],
    "incense": ["incense", "sticks"],
    "fruit": ["fruits"],
    "cement": ["cement"],
    "paint": ["paint", "varnish"],
    "zaroori": ["required", "declaration"],
    "likhna": ["declaration", "required"],
}

COMMON = {"package", "packet", "declaration", "required", "label", "pack", "packed", "pre", "made"}


def _norm(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _tokens(s: str) -> set[str]:
    return {
        _norm(w)
        for w in re.findall(r"[a-z0-9]+", s.lower())
        if len(w) > 2 and w not in STOPWORDS
    }


def _expanded_query(question: str) -> set[str]:
    base = _tokens(question)
    extra = set()
    for w in re.findall(r"[a-z0-9]+", question.lower()):
        for syn in SYNONYMS.get(w, []):
            extra.add(_norm(syn))
    return base | extra


def chunk_text(c: dict) -> str:
    if c.get("text"):
        return c["text"]
    if c.get("paragraphs"):
        return "\n".join(c["paragraphs"])
    if c.get("table"):
        rows = c["table"].get("rows", [])
        return "\n".join(" | ".join(str(v) for v in r.values()) for r in rows)
    if c.get("amendments"):
        return "\n".join(f"{a.get('notification', '')}: {a.get('change', '')}" for a in c["amendments"])
    return ""



def search_verified(chunks: list[dict], question: str, k: int = 3) -> list[dict]:
    q = _expanded_query(question)
    scored = []
    for c in chunks:
        if c.get("verified_against_gazette") is not True  and c.get("verified_against_consolidated_act") is not True:
            continue
        head = _tokens(f"{c.get('id', '')} {c.get('heading', '')}")
        body = _tokens(chunk_text(c))
        score = 0.0
        for w in q & (head | body):
            weight = 0.3 if w in COMMON else 1.0
            score += weight * (2 if w in head else 1)
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:k]]


def _ask_gemini(context: str, question: str) -> str:
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    prompt = (
        "You answer questions about the Legal Metrology (Packaged Commodities) Rules, 2011. "
        "Use ONLY the rule texts given below. "
        "Give a direct answer first, in one or two sentences. "
        "If a related provision is present in the texts, explain what it says, even if it does not use the same words as the question "
        "(for example, 'expiry date' may be covered by 'best before or use before' or by month and year declarations). "
        "Only say the texts do not contain the answer if no related provision exists at all. "
        "Do not add facts from outside the texts. Mention the rule id(s) you used in square brackets. "
        "Answer in the same language as the question (Hindi, English, or Hinglish).\n\n"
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
def search_all(rules: list[dict], acts: list[dict], question: str, k: int = 4) -> list[dict]:
    pool = [c for c in acts if c.get("verified_against_consolidated_act") is True] + rules
    return search_verified(pool, question, k=k)