'''NOT NECESSARY SCRIPT ONLY USED FOR PRINTING THE JOURNEL
  TABLE IN A READABLE FORMAT FOR TESTING PURPOSES'''
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import SessionLocal
from app.models.journal_entry import JournalEntry
from app.models.journal_line import JournalLine
from app.models.chart_of_account import ChartOfAccount
from sqlalchemy import select


def main():
    with SessionLocal() as db:
        entry = db.scalar(
            select(JournalEntry).where(
                JournalEntry.entry_id == "JE-000105"
            )
        )

        if entry is None:
            print("Journal entry JE-000105 not found.")
            return

        print(f"\nJournal Entry: {entry.entry_id}")
        print(f"Date: {entry.entry_date}")
        print(f"Description: {entry.description}\n")

        lines = db.execute(
    select(JournalLine, ChartOfAccount)
    .join(
        ChartOfAccount,
        JournalLine.account_code == ChartOfAccount.account_code,
    )
    .where(JournalLine.entry_id == entry.entry_id)
).all()

        print(
            f"{'Account Code':<15} {'Account Name':<35}"
            f"{'Debit':>15} {'Credit':>15}"
        )
        print("-" * 80)

        total_debit = 0.0
        total_credit = 0.0

        for line, account in lines:
            debit = float(line.debit or 0)
            credit = float(line.credit or 0)

            print(
                f"{account.account_code:<15} "
                f"{account.account_name:<35}"
                f"{debit:>15,.2f} {credit:>15,.2f}"
            )

            total_debit += debit
            total_credit += credit

        print("-" * 80)
        print(f"{'TOTAL':<50}{total_debit:>15,.2f} {total_credit:>15,.2f}")
        print(f"\nBalanced: {abs(total_debit - total_credit) < 0.01}")


if __name__ == "__main__":
    main()
