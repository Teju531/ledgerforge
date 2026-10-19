import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_FILE = DATA_DIR / "departments.json"

departments = [
    {"id": 1, "name": "Engineering"},
    {"id": 2, "name": "Finance"},
    {"id": 3, "name": "Human Resources"},
    {"id": 4, "name": "Marketing"},
    {"id": 5, "name": "Sales"},
    {"id": 6, "name": "Operations"},
    {"id": 7, "name": "Legal"},
    {"id": 8, "name": "Customer Support"},
    {"id": 9, "name": "Product"},
    {"id": 10, "name": "Data Science"},
    {"id": 11, "name": "IT"},
]

DATA_DIR.mkdir(parents=True, exist_ok=True)

with DATA_FILE.open("w", encoding="utf-8") as file:
    json.dump(departments, file, indent=2)

print(f"Successfully seeded {len(departments)} departments.")
