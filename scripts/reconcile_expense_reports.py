# Standard library imports for CSV handling, filesystem path navigation, grouped aggregations, and exact decimals
import csv
from pathlib import Path
from collections import defaultdict
from decimal import Decimal

# Local application imports for database connectivity, business services, and database models
from app.database import SessionLocal
from app.services.expense_service import get_vendor_monthly_spend
from app.models import Expense
from sqlalchemy import func

# Resolve base paths relative to the current script file
PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = PROJECT_DIR / "data" / "csv" / "expenses.csv"
OUTPUT_FILE = PROJECT_DIR / "output" / "expense_reconciliation.csv"


def load_csv_totals():
    """Calculate baseline monthly bill counts and monetary totals directly from the source CSV."""

    # Initialize a default dictionary structure to aggregate bill count and total amount by 'YYYY-MM'
    monthly_totals = defaultdict(
        lambda: {"bill_count": 0, "total_amount": Decimal("0.00")}
    )

    # Read source CSV file using 'utf-8-sig' to automatically handle potential Byte Order Marks (BOM)
    with open(CSV_FILE, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        # Aggregate monthly figures using the first 7 characters of expense_date ('YYYY-MM')
        for row in reader:
            month = row["expense_date"][:7]

            monthly_totals[month]["bill_count"] += 1
            monthly_totals[month]["total_amount"] += Decimal(
                row["total_amount"]
            )

    return monthly_totals


def main():
    """Reconcile monthly expense totals between the source CSV and database aggregation, then output an audit report."""
    # Compute ground-truth totals from the flat file
    csv_totals = load_csv_totals()
    # Open database connection session
    db = SessionLocal()

    try:
        evidence = []

        # Compare monthly figures chronologically
        for month_key, csv_data in sorted(csv_totals.items()):
            year, month = map(int, month_key.split("-"))

            # Query the database service for approved and paid vendor spend in the given month
            report = get_vendor_monthly_spend(
                db,
                year=year,
                month=month,
            )

            # Sum total bill counts and amount totals from database report rows
            db_count = sum(row["bill_count"] for row in report)

            db_total = sum(
                (row["total_amount"] for row in report),
                Decimal("0.00"),
            )

            csv_count = csv_data["bill_count"]
            csv_total = csv_data["total_amount"]

            # Calculate monetary variance
            difference = db_total - csv_total

            # Verify that both count and financial totals match exactly with zero variance
            passed = (
                db_count == csv_count
                and difference == Decimal("0.00")
            )

            # Record audit row for output serialization
            evidence.append({
                "month": month_key,
                "csv_bill_count": csv_count,
                "database_bill_count": db_count,
                "csv_total": f"{csv_total:.2f}",
                "database_total": f"{db_total:.2f}",
                "difference": f"{difference:.2f}",
                "status": "PASS" if passed else "FAIL",
            })

        # Ensure target output directory exists
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

        # Export reconciliation evidence to CSV
        with open(
            OUTPUT_FILE,
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=evidence[0].keys(),
            )
            writer.writeheader()
            writer.writerows(evidence)

        # Query total count of all expense records present in the database table
        total_records = db.query(
            func.count(Expense.expense_id)
        ).scalar()

        # Count passed vs failed reconciliation periods
        passed_months = sum(
            row["status"] == "PASS" for row in evidence
        )

        failed_months = len(evidence) - passed_months

        # Display formatted reconciliation summary table in stdout
        print("\nMONTHLY EXPENSE RECONCILIATION")
        print("=" * 85)

        for row in evidence:
            print(
                f"{row['month']} | "
                f"CSV: {row['csv_bill_count']:3d} | "
                f"DB: {row['database_bill_count']:3d} | "
                f"Difference: {row['difference']:>12} | "
                f"{row['status']}"
            )

        print("=" * 85)
        print(f"Database records: {total_records}")
        print(f"Months passed:    {passed_months}")
        print(f"Months failed:    {failed_months}")
        print(f"Evidence saved:   {OUTPUT_FILE}")

        # Exit with error status if any variance is detected
        if failed_months:
            raise SystemExit("RECONCILIATION FAILED")

        print("\nRECONCILIATION SUCCESSFUL")

    finally:
        # Guarantee database session cleanup
        db.close()


if __name__ == "__main__":
    main()