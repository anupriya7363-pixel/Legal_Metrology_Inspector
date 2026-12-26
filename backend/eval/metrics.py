import json
import re
import numpy as np
import sys
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


SYNONYMS = {"weight": "mass", "weights": "mass"}


def stem(w):
    if len(w) > 4 and w.endswith("e"):
        w = w[:-1]
    for suf in ("ations", "ation", "ings", "ing", "ers", "er", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def tokenize(text):
    words = re.findall(r"\w+", text.lower())
    return [stem(SYNONYMS.get(w, w)) for w in words]


def chunk_body(c):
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
    return "\n".join(parts)


def load_corpus():
    rules = json.load(open("backend/data/rules_chunks.json", encoding="utf-8"))["chunks"]
    acts = json.load(open("backend/data/act_chunks.json", encoding="utf-8"))["chunks"]
    selected = [c for c in rules if c.get("verified_against_gazette") is True]
    selected += [c for c in acts if c.get("verified_against_consolidated_act") is True]
    return [{"id": c["id"], "text": (c.get("heading") or "") + " " + chunk_body(c)} for c in selected]


def minmax(x):
    x = np.asarray(x, dtype=float)
    rng = x.max() - x.min()
    return (x - x.min()) / rng if rng > 0 else np.zeros_like(x)


def ranked_ids(scores, corpus):
    order = np.argsort(-np.asarray(scores))
    return [corpus[i]["id"] for i in order]


if __name__ == "__main__":
    corpus = load_corpus()
    print("Corpus size:", len(corpus))
    qpath = sys.argv[1] if len(sys.argv) > 1 else "backend/eval/questions.json"
    questions = json.load(open(qpath, encoding="utf-8"))
    bm25 = BM25Okapi([tokenize(c["text"]) for c in corpus])
    model = SentenceTransformer(MODEL_NAME)
    doc_emb = model.encode([c["text"] for c in corpus], normalize_embeddings=True, show_progress_bar=False)

    gold_qs = [q for q in questions if q["gold_id"] is not None]
    neg_qs = [q for q in questions if q["gold_id"] is None]

    rankings = {"BM25": [], "Embed": [], "Hybrid": []}
    print(f"\n{'#':>3} {'gold':<40} {'BM25':>5} {'Embed':>6} {'Hybrid':>7}")
    for n, q in enumerate(gold_qs, 1):
        bm_scores = bm25.get_scores(tokenize(q["question"]))
        q_emb = model.encode(q["question"], normalize_embeddings=True)
        em_scores = doc_emb @ q_emb
        hy_scores = minmax(bm_scores) + minmax(em_scores)

        method_scores = {"BM25": bm_scores, "Embed": em_scores, "Hybrid": hy_scores}
        row = []
        for name, s in method_scores.items():
            ids = ranked_ids(s, corpus)
            rankings[name].append((q["gold_id"], ids))
            row.append(ids.index(q["gold_id"]) + 1)
        print(f"{n:>3} {q['gold_id']:<40} {row[0]:>5} {row[1]:>6} {row[2]:>7}")

    print("\nMetrics (gold questions only):")
    print(f"{'Method':<8} {'hit@1':>6} {'hit@5':>6} {'MRR':>6}")
    for name, items in rankings.items():
        ranks = [ids.index(g) + 1 for g, ids in items]
        hit1 = sum(r == 1 for r in ranks) / len(ranks)
        hit5 = sum(r <= 5 for r in ranks) / len(ranks)
        mrr = sum(1 / r for r in ranks) / len(ranks)
        print(f"{name:<8} {hit1:>6.2f} {hit5:>6.2f} {mrr:>6.2f}")

    print("\nNegative questions (no correct answer in corpus), top-1 per method:")
    for q in neg_qs:
        bm_top = ranked_ids(bm25.get_scores(tokenize(q["question"])), corpus)[0]
        q_emb = model.encode(q["question"], normalize_embeddings=True)
        em_top = ranked_ids(doc_emb @ q_emb, corpus)[0]
        print(f"  BM25: {bm_top} | Embed: {em_top}")