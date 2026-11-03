'''THIS FILE IS USED FOR MANAGING DEPENDENCIES IN THE APPLICATION.
IT PROVIDES A FUNCTION TO GET A DATABASE SESSION FOR USE IN ROUTES AND SERVICES.'''
from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
