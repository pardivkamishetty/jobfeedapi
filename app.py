import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from jobfeed.feed import load, search

app = FastAPI(
    title="Job Feed API",
    description="Search and filter fresher job opportunities.",
    version="1.0.0",
)

# Allow your separately hosted frontend to call this API.
# Restrict origins to your frontend domain after deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

DATA_PATH = Path(__file__).parent / "data" / "jobs.json"


@app.get("/")
def home():
    return {
        "message": "Job Feed API is running",
        "docs": "/docs",
    }


@app.get("/jobs")
def get_jobs(
    city: str | None = Query(default=None),
    q: str | None = Query(default=None),
    fresher_only: bool = Query(default=True),
):
    try:
        jobs = load(DATA_PATH)

        results = search(
            jobs=jobs,
            city=city,
            role_contains=q,
            fresher_only=fresher_only,
        )

        return results

    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="Job dataset not found.",
        )

    except (json.JSONDecodeError, ValueError):
        raise HTTPException(
            status_code=500,
            detail="Unable to read job dataset.",
        )
