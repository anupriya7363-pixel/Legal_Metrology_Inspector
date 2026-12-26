from rank_bm25 import BM25Okapi
import re
from load_chunks import load_verified_chunks

def tokenize(text):
    return re.findall(r"\w+", text.lower())

if __name__ == "__main__":
    chunks = load_verified_chunks()
    corpus = [tokenize(c["heading"] + " " + c["text"]) for c in chunks]
    bm25 = BM25Okapi(corpus)

    queries = [
        "what is the net quantity declaration rule",
        "mrp must be printed on package",
        "is approximately allowed in quantity declaration",
    ]
    for q in queries:
        scores = bm25.get_scores(tokenize(q))
        top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:3]
        print("\nQuery:", q)
        for i in top:
            print(f"  {scores[i]:.2f}  {chunks[i]['id']}")