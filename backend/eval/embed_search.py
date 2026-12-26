from sentence_transformers import SentenceTransformer
import numpy as np
from load_chunks import load_verified_chunks

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

QUERIES = [
    "what is the net quantity declaration rule",
    "mrp must be printed on package",
    "is approximately allowed in quantity declaration",
]

if __name__ == "__main__":
    chunks = load_verified_chunks()
    model = SentenceTransformer(MODEL_NAME)

    doc_texts = [c["heading"] + " " + c["text"] for c in chunks]
    doc_emb = model.encode(doc_texts, normalize_embeddings=True, show_progress_bar=False)

    for q in QUERIES:
        q_emb = model.encode(q, normalize_embeddings=True)
        scores = np.dot(doc_emb, q_emb)
        top = np.argsort(scores)[::-1][:3]
        print("\nQuery:", q)
        for i in top:
            print(f"  {scores[i]:.2f}  {chunks[i]['id']}")