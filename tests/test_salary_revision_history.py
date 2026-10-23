from app.database import SessionLocal
from app.services.salary_service import get_revision_history


def test_get_revision_history_for_existing_employee():
    with SessionLocal() as db:
        history = get_revision_history(db, "EMP-0001")

        assert isinstance(history, list)
        assert len(history) > 0

        dates = [revision.effective_from for revision in history]
        assert dates == sorted(dates, reverse=True)
