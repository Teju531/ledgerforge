# Import query constructor and database constraint error types from SQLAlchemy
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

# Local application database session and Expense ORM model
from app.database import SessionLocal
from app.models import Expense


def test_database_rejects_duplicate_vendor_bill():
    """Verify that database-level unique constraints reject duplicate vendor bills."""
    # Establish a local database session
    db = SessionLocal()

    try:
        # Fetch an arbitrary existing expense record to source live test data
        existing = db.scalars(
            select(Expense).limit(1)
        ).first()

        # Guard clause in case the database contains no initial expense records
        if existing is None:
            raise RuntimeError("No existing expense found.")

        # Construct a duplicate bill using a new primary key but identical (vendor_id, bill_reference)
        duplicate = Expense(
            expense_id="EXP-UNIQUE-TEST",
            expense_date=existing.expense_date,
            category_account=existing.category_account,
            vendor_id=existing.vendor_id,
            bill_reference=existing.bill_reference,
            description="Duplicate constraint test",
            department_id=existing.department_id,
            amount_excl_gst=existing.amount_excl_gst,
            gst_rate_percent=existing.gst_rate_percent,
            gst_amount=existing.gst_amount,
            total_amount=existing.total_amount,
            due_date=existing.due_date,
            status="SUBMITTED",
            submitted_by=existing.submitted_by,
        )

        try:
            # Stage and flush the record to invoke the database unique constraint check
            db.add(duplicate)
            db.flush()

            # Fail the test if the duplicate record was accepted without error
            raise AssertionError(
                "Database accepted a duplicate vendor bill!"
            )

        except IntegrityError:
            # Successfully caught unique constraint violation; rollback dirty transaction state
            db.rollback()
            print("PASS: PostgreSQL rejected the duplicate bill.")
            print("PASS: Transaction rolled back.")
            print("Existing expense records remain unchanged.")

    finally:
        # Guarantee session closure and connection pool release
        db.close()


if __name__ == "__main__":
    main()