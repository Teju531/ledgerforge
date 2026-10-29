import sys
from pathlib import Path

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import SessionLocal
from app.services.chart_of_accounts_service import load_chart_of_accounts


def main() -> None:
    with SessionLocal() as db:
        count = load_chart_of_accounts(db)
        print(f"Chart of accounts import complete. Added {count} accounts.")


if __name__ == "__main__":
    main()
