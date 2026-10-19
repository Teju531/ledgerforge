
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="LedgerForge API",
    description="A starter API for the LedgerForge internship task.",
    version="0.0.1",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "departments.json"


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/departments")
def get_departments():
    if not DATA_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail="Department data not seeded. Run the seed script first.",
        )

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            departments = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Could not read department data.",
        ) from exc

    return departments
