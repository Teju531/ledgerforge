
'''THIS FILE IS USED FOR IMPORTING OFFICIAL JOURNAL ENTRIES AND LINES FROM CSV FILES.
IT ENSURES THAT THE CSV DATA MATCHES THE DATABASE SCHEMA AND THAT ALL REFERENCES
 ARE VALID BEFORE INSERTING THE DATA INTO THE DATABASE.'''
import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chart_of_account import ChartOfAccount
from app.models.journal_entry import JournalEntry
from app.models.journal_line import JournalLine


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def import_official_journals(
    db: Session,
    data_dir: str | Path = "data/csv",
) -> dict[str, int]:
    """Import official journal entries and lines without replacing existing rows."""

    directory = Path(data_dir)
    entries_path = directory / "journal_entries.csv"
    lines_path = directory / "journal_lines.csv"

    if not entries_path.is_file() or not lines_path.is_file():
        raise FileNotFoundError(
            f"Expected journal_entries.csv and journal_lines.csv in {directory}"
        )

    entries = _read_csv(entries_path)
    lines = _read_csv(lines_path)

    try:
        # Load all available chart of accounts codes in one database query.
        accounts = set(
            db.scalars(
                select(ChartOfAccount.account_code)
            ).all()
        )

        entry_ids = {row["entry_id"] for row in entries}
        line_entry_ids = {row["entry_id"] for row in lines}

        missing_entries = line_entry_ids - entry_ids
        if missing_entries:
            raise ValueError(
                f"Journal lines reference missing CSV entries: "
                f"{list(missing_entries)[:5]}"
            )

        # Fetch existing journal entry IDs in bulk instead of querying each row.
        existing_entry_ids = set()
        if entry_ids:
            existing_entry_ids = set(
                db.scalars(
                    select(JournalEntry.entry_id).where(
                        JournalEntry.entry_id.in_(entry_ids)
                    )
                ).all()
            )

        new_entries = []

        for row in entries:
            if row["entry_id"] in existing_entry_ids:
                continue

            created_at = row.get("created_at", "").strip()

            new_entries.append(
                JournalEntry(
                    entry_id=row["entry_id"],
                    entry_date=date.fromisoformat(row["entry_date"]),
                    posting_period=row["posting_period"],
                    financial_year=row["financial_year"],
                    description=row["description"],
                    source_type=row["source_type"],
                    source_id=row["source_id"],
                    status=row["status"],
                    total_debit=Decimal(row["total_debit"]),
                    total_credit=Decimal(row["total_credit"]),
                    reversal_of_source_id=(
                        row.get("reversal_of_source_id", "").strip() or None
                    ),
                    created_by=row.get("created_by", "").strip() or None,
                    created_at=(
                        datetime.fromisoformat(created_at)
                        if created_at
                        else datetime.utcnow()
                    ),
                )
            )

        # Add all new journal entries together.
        db.add_all(new_entries)

        # Entries must exist before their lines are inserted.
        db.flush()

        # Fetch existing journal line IDs in bulk instead of querying each row.
        line_ids = {row["line_id"] for row in lines}
        existing_line_ids = set()

        if line_ids:
            existing_line_ids = set(
                db.scalars(
                    select(JournalLine.line_id).where(
                        JournalLine.line_id.in_(line_ids)
                    )
                ).all()
            )

        added_lines = 0
        new_lines = []

        for row in lines:
            if row["line_id"] in existing_line_ids:
                continue

            account_code = row["account_code"]
            if account_code not in accounts:
                raise ValueError(
                    f"Unknown account {account_code} in line {row['line_id']}. "
                    "Load the chart of accounts first."
                )

            new_lines.append(
                JournalLine(
                    line_id=row["line_id"],
                    entry_id=row["entry_id"],
                    line_no=int(row["line_no"]),
                    account_code=account_code,
                    debit=Decimal(row["debit"]),
                    credit=Decimal(row["credit"]),
                    cost_center_department_id=(
                        row.get("cost_center_department_id", "").strip() or None
                    ),
                    line_description=(
                        row.get("line_description", "").strip() or None
                    ),
                )
            )
            added_lines += 1

        # Insert all new journal lines together.
        db.add_all(new_lines)

        db.commit()

        return {
            "entries_in_csv": len(entries),
            "lines_in_csv": len(lines),
            "lines_added": added_lines,
        }

    except Exception:
        db.rollback()
        raise
