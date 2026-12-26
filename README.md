# Legal Metrology Inspector

A RAG search app over the Legal Metrology (Packaged Commodities) Rules, 2011 and the Legal Metrology Act, 2009. Ask a question in English, Hindi, or Hinglish, and get an answer with citations to the rule sections.

- Live frontend: https://legal-metrology-inspector.vercel.app
- Backend API: https://legal-metrology-inspector-1.onrender.com (`/health`, `/ask-search`, `/rules`, `/act`)

## Problem

Packaged-goods rules (MRP, net quantity, declarations, permitted units, misleading words) are long and written in legal English. This app lets a consumer ask a plain question and see the rule text that answers it.

## Stack

- **Backend:** FastAPI, deployed on Render
- **Database:** Neon Postgres
- **LLM:** Gemini API (`gemini-3.5-flash-lite`), answers constrained to the retrieved rule text
- **Frontend:** React + Vite, deployed on Vercel. English/Hindi toggle, light/dark theme.
- **Evaluation:** rank_bm25, sentence-transformers (`paraphrase-multilingual-MiniLM-L12-v2`), scikit-learn (TF-IDF + logistic regression)

## Data

- `backend/data/rules_chunks.json`: 104 chunks from the 2011 Rules (original notification, amendments not applied in the chunks). 99 are marked verified against the Gazette.
- `backend/data/act_chunks.json`: 26 chunks from the Act, verified against the consolidated Act (7 May 2026), not yet against the Gazette.

Verification rule: a chunk is marked `verified_against_gazette: true` only after a visual check of the scanned Gazette page. OCR or secondary sources do not count.

Open verification items: Rule 6(4A)(d), Rule 6(8), Fourth Schedule row 14 (Honey), and G.S.R. 418(E) and 778(E), which are currently marked unverified because the earlier check used a DCA PDF. Rule 7 amendments from 2025 to 2026 also need checking.

## Retrieval evaluation

Corpus: 125 chunks (99 verified Rules + 26 Act). Gold questions are linked to a single correct chunk ID.

**Dev set (38 gold questions, 3 out-of-scope)**

| Method | hit@1 | hit@5 | MRR |
|---|---|---|---|
| BM25 (before fix) | 0.66 | 0.97 | 0.77 |
| BM25 (after light stemming + `weight`→`mass`) | 0.76 | 0.97 | 0.84 |
| Embeddings | 0.68 | 0.89 | 0.78 |
| Hybrid (min-max BM25 + embeddings) | 0.76 | 1.00 | 0.85 |

**Held-out set (12 gold questions, 2 out-of-scope, written after the fix and not used for tuning)**

| Method | hit@1 | hit@5 | MRR |
|---|---|---|---|
| BM25 | 0.75 | 1.00 | 0.83 |
| Embeddings | 0.50 | 0.92 | 0.70 |
| Hybrid | 0.83 | 1.00 | 0.90 |

The BM25 tokenizer fix was chosen by looking at dev-set failures. Its held-out hit@1 (0.75) is close to its dev hit@1 (0.76), which suggests it did not overfit, but 12 questions is a small sample.

## Complaint classifier

Five labels: `MRP_OVERCHARGE`, `MISSING_DECLARATION`, `QUANTITY_SHORT`, `MISLEADING_WORDS`, `NON_STANDARD_WEIGHT`. Dataset: 60 hand-written complaints in English and Hinglish, 12 per label. Model: character n-gram TF-IDF (2 to 5) with logistic regression.

| Evaluation | Accuracy | Macro F1 |
|---|---|---|
| Hold-out (15 test items) | 0.867 | 0.85 |
| 5-fold stratified CV | 0.867 ± 0.085 | 0.857 ± 0.084 |

These numbers are illustrative only. The complaints were written by the same author who built the model, in one consistent style, so they do not measure real-world performance.

## Failures and limitations

**Retrieval**
- The live `/ask-search` endpoint uses a keyword-overlap scorer (`search_verified` in `rules_qa.py`), not the BM25 or hybrid method evaluated above. The evaluated methods are not yet wired into production.
- Embeddings are weak on Hinglish queries and short legal phrasing. Held-out example: "ek package mein do products" ranks the correct chunk at 42.
- Vocabulary mismatch hurts BM25: "do" vs "more than one", "sirf number" vs "number", "weight" vs "mass". The `weight`→`mass` synonym was added after seeing dev failures.
- Out-of-scope questions (cryptocurrency, food delivery, solar panels, pet food, mobile warranty) still return top-ranked chunks, because there is no score threshold. The LLM prompt tells the model to say when the texts do not contain the answer, and in testing it did so for at least one question, but this is not a guaranteed safeguard.
- Rules 6(4A)(d), 6(8) and the Fourth Schedule are excluded from retrieval until verified.

**Classifier**
- Main confusion is QUANTITY_SHORT vs MISSING_DECLARATION. Both use negation words ("nahi", "sirf", "kam"), and the hold-out errors were both of this type.
- Many complaints contain two violations (for example, a short quantity and a misleading word), but the dataset allows only one label. Multi-label classification is future work.
- Price and weight vocabulary overlap, so some MRP complaints go to NON_STANDARD_WEIGHT and the reverse.
- No clear effect of language was observed, but the sample is too small to conclude anything.

**General**
- Act results are verified only against the consolidated Act, not the Gazette.
- Free-tier Render sleeps, so the first request can take 30 to 60 seconds.
- The Hindi UI text does not render on some devices without a Devanagari font. Fix planned: load Noto Sans Devanagari.

## Running locally

Backend (from `backend/`):
```
python -m uvicorn app.main:app --reload --port 8000
```
Requires `GEMINI_API_KEY` and the Neon database connection string in the environment.

Frontend (from `frontend/`):
```
npm run dev
```
`frontend/.env` sets `VITE_API_URL` (the Render backend URL). The app falls back to the Render URL if the variable is missing.

Evaluation scripts (run from the project root):
```
python backend/eval/metrics.py                      # dev set
python backend/eval/metrics.py backend/eval/heldout.json
python backend/eval/classify.py
python backend/eval/error_analysis.py
```

## Status

Working: search over the rules with citations (live), English/Hindi toggle, light/dark theme, retrieval and classifier evaluation scripts.

Not built yet: label photo scanning, complaint drafts, login, human review.

## Future work

- Wire the evaluated retriever (BM25 or hybrid) into the live endpoint, and add a score threshold for out-of-scope questions.
- Complete the pending Gazette visual checks and re-run evaluation.
- Build a real complaint dataset, and measure the classifier on it.
- Multi-label complaint classification.
- Label OCR (EasyOCR or PaddleOCR) for MRP, net quantity and manufacturer, with OpenCV preprocessing.
- Field extraction (regex first, then a token classifier) and a rule check with Pydantic validation.
- Complaint drafting with a human approval step before anything is sent. Low-confidence fields or detected violations go to a reviewer first. Expiry-date issues fall under FSSAI, not Legal Metrology, so the complaint authority must be routed separately.
- Clustering of complaints (K-Means, DBSCAN) with silhouette scores, stated as illustrative.
- LangChain and FAISS/Chroma, after the retrieval theory is understood.
- MLflow tracking and Docker deployment.

Before you publish: check the numbers above against your latest run output, and confirm the Vercel and Render URLs are still live.
