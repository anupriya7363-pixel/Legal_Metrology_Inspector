from fastapi import FastAPI

app = FastAPI(title="Legal Metrology Inspector API")


@app.get("/health")
def health():
    return {"status": "ok"}