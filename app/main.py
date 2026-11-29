import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .parser import parse_request

BASE = Path(__file__).parent
WORKERS = json.loads((BASE / "workers.json").read_text(encoding="utf-8"))

app = FastAPI(title="Worker Setu")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


class SpokenRequest(BaseModel):
    text: str


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/request")
def handle_request(body: SpokenRequest):
    parsed = parse_request(body.text)
    matches = []
    for s in parsed["skills"]:
        pool = [w for w in WORKERS if w["skill"] == s["key"]]
        pool.sort(key=lambda w: (w["town"] != parsed["location"], w["daily_rate"]))
        chosen = pool[: s["count"]]
        matches.append({"skill": s["key"], "en": s["en"], "te": s["te"], "needed": s["count"],
                        "workers": chosen, "shortfall": max(s["count"] - len(chosen), 0)})
    return {"transcript": body.text, "parsed": parsed, "matches": matches}
