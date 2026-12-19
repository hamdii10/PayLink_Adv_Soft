from fastapi import FastAPI
app = FastAPI(title="PayLink", version="0.1.0")
@app.get("/health")
def health():
    return {"status": "ok", "phase": 1}
