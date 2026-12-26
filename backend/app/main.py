import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.rules_qa import answer_from_rule, answer_from_chunks, search_verified, search_all

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(title="Legal Metrology Inspector API")
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173","https://legal-metrology-inspector.vercel.app",],
    allow_methods=["*"],
    allow_headers=["*"],
)

RULES_PATH = Path(__file__).resolve().parents[1] / "data" / "rules_chunks.json"
ACT_PATH = Path(__file__).resolve().parents[1] / "data" / "act_chunks.json"


def check_db() -> tuple[bool, str | None]:
    url = os.getenv("DATABASE_URL")
    if not url:
        return False, "DATABASE_URL not set"
    try:
        with psycopg.connect(url, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return True, None
    except Exception as exc:
        # Sirf exception ka type return karte hain, taaki connection string leak na ho
        return False, type(exc).__name__


def load_chunks() -> list[dict]:
    with open(RULES_PATH, encoding="utf-8") as f:
        return json.load(f)["chunks"]


def load_act_chunks() -> list[dict]:
    with open(ACT_PATH, encoding="utf-8") as f:
        d = json.load(f)
    return d["chunks"] if isinstance(d, dict) and "chunks" in d else d


@app.get("/health")
def health():
    ok, err = check_db()
    if ok:
        return {"status": "ok", "db": "ok"}
    return JSONResponse(
        status_code=503,
        content={"status": "degraded", "db": "error", "detail": err},
    )


@app.get("/rules")
def list_rules():
    return [
        {"id": c["id"], "verified_against_gazette": c.get("verified_against_gazette")}
        for c in load_chunks()
    ]


@app.get("/rules/{rule_id}")
def get_rule(rule_id: str):
    for c in load_chunks():
        if c["id"] == rule_id:
            return c
    return JSONResponse(status_code=404, content={"detail": "rule not found"})


class AskRequest(BaseModel):
    rule_id: str
    question: str


@app.post("/ask")
def ask(req: AskRequest):
    for c in load_chunks():
        if c["id"] == req.rule_id:
            if c.get("verified_against_gazette") is not True:
                return JSONResponse(
                    status_code=409,
                    content={"detail": "rule not verified; answer withheld"},
                )
            return {"rule_id": req.rule_id, "answer": answer_from_rule(c, req.question)}
    return JSONResponse(status_code=404, content={"detail": "rule not found"})


class SearchRequest(BaseModel):
    question: str


@app.post("/ask-search")
def ask_search(req: SearchRequest):
    hits = search_all(load_chunks(), load_act_chunks(), req.question)
    if not hits:
        return JSONResponse(status_code=404, content={"detail": "no verified rule matched"})
    return {
        "sources": [h["id"] for h in hits],
        "answer": answer_from_chunks(hits, req.question),
    }


@app.get("/act")
def list_act():
    return [
        {
            "id": c["id"],
            "section": c.get("section"),
            "verified_against_gazette": c.get("verified_against_gazette"),
            "effective_status": c.get("effective_status"),
        }
        for c in load_act_chunks()
    ]


@app.get("/act/{section}")
def get_act_section(section: str):
    hits = [c for c in load_act_chunks() if str(c.get("section")) == section]
    if not hits:
        return JSONResponse(status_code=404, content={"detail": "section not found"})
    return hits