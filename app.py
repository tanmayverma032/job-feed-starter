from pathlib import Path
from typing import Optional

from fastapi import FastAPI

from jobfeed.feed import load, search

DATA_PATH = Path(__file__).resolve().parent / "data" / "jobs.json"
JOBS = load(DATA_PATH)

app = FastAPI(title="Job Feed API")


@app.get("/")
def root():
    return {"status": "ok", "endpoint": "/jobs?city=Pune&q=analyst"}


@app.get("/jobs")
def get_jobs(city: Optional[str] = None, q: Optional[str] = None, fresher_only: bool = True):
    return search(JOBS, city=city, role_contains=q, fresher_only=fresher_only)
