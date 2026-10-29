import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import SessionLocal
from app.services.journal_import_service import import_official_journals


def main() -> None:
    with SessionLocal() as db:
        result = import_official_journals(db)
        print("Official journal import completed.")
        for key, value in result.items():
            print(f"{key}: {value}")


if __name__ == "__main__":
    main()
