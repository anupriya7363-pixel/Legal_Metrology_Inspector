import os

import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="Legal Metrology Inspector API")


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


@app.get("/health")
def health():
    ok, err = check_db()
    if ok:
        return {"status": "ok", "db": "ok"}
    return JSONResponse(
        status_code=503,
        content={"status": "degraded", "db": "error", "detail": err},
    )