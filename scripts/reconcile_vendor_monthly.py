# Standard library imports for CSV handling, filesystem operations, default-keyed grouping, and decimal arithmetic
import csv
from pathlib import Path
from collections import defaultdict
from decimal import Decimal

# Local application imports for database sessions and vendor spend reporting services
from app.database import SessionLocal
from app.services.expense_service import get_vendor_monthly_spend

# Define project root and input/output file paths relative to script location
PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_FILE = PROJECT_DIR / "data" / "csv" / "expenses.csv"
OUTPUT_FILE = PROJECT_DIR / "output" / "vendor_monthly_reconciliation.csv"


def load_csv_totals():
    """Group and sum original CSV expenses by composite key (YYYY-MM, vendor_id)."""

    # Track bill count and total monetary amount per (month, vendor) pair
    totals = defaultdict(
        lambda: {
            "bill_count": 0,
            "total_amount": Decimal("0.00"),
        }
    )

    # Read source CSV file handling potential UTF-8 Byte Order Marks
    with open(CSV_FILE, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        # Iterate over records and aggregate by (month, vendor_id)
        for row in reader:
            month = row["expense_date"][:7]
            vendor_id = row["vendor_id"]
            key = (month, vendor_id)

            totals[key]["bill_count"] += 1
            totals[key]["total_amount"] += Decimal(
                row["total_amount"]
            )

    return totals


def main():
    """Reconcile vendor spend between the raw CSV source and the database aggregation, generating an audit report."""
    # Precompute baseline totals grouped by (month, vendor_id) from the CSV source
    csv_totals = load_csv_totals()
    # Initialize the database session
    db = SessionLocal()

    try:
        database_totals = {}

        # Extract distinct sorted year-month periods present in the source dataset
        months = sorted({key[0] for key in csv_totals})

        # Query the database service for each active month
        for month_key in months:
            year, month = map(int, month_key.split("-"))

            # Retrieve approved and paid vendor spend aggregations from the database
            report = get_vendor_monthly_spend(
                db,
                year=year,
                month=month,
            )

            # Store results mapped by composite key (month, vendor_id)
            for row in report:
                key = (month_key, row["vendor_id"])

                database_totals[key] = {
                    "vendor_name": row["vendor_name"],
                    "bill_count": row["bill_count"],
                    "total_amount": row["total_amount"],
                }

        # Union all distinct (month, vendor_id) keys across both datasets to catch omissions in either source
        all_keys = sorted(set(csv_totals) | set(database_totals))

        evidence = []

        # Perform side-by-side reconciliation for every composite key
        for key in all_keys:
            month_key, vendor_id = key

            # Fetch CSV baseline values with zeroed fallbacks
            csv_data = csv_totals.get(
                key,
                {
                    "bill_count": 0,
                    "total_amount": Decimal("0.00"),
                },
            )

            # Fetch Database aggregated values with default fallbacks
            db_data = database_totals.get(
                key,
                {
                    "vendor_name": "Missing from database",
                    "bill_count": 0,
                    "total_amount": Decimal("0.00"),
                },
            )

            # Calculate variances in transaction count and financial totals
            count_difference = (
                db_data["bill_count"] - csv_data["bill_count"]
            )

            amount_difference = (
                db_data["total_amount"] - csv_data["total_amount"]
            )

            # Both count and financial amounts must match exactly
            passed = (
                count_difference == 0
                and amount_difference == Decimal("0.00")
            )

            # Record audit row for export
            evidence.append({
                "month": month_key,
                "vendor_id": vendor_id,
                "vendor_name": db_data["vendor_name"],
                "csv_bill_count": csv_data["bill_count"],
                "database_bill_count": db_data["bill_count"],
                "csv_total": f'{csv_data["total_amount"]:.2f}',
                "database_total": f'{db_data["total_amount"]:.2f}',
                "amount_difference": f"{amount_difference:.2f}",
                "status": "PASS" if passed else "FAIL",
            })

        # Ensure the output directory exists
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

        # Write detailed reconciliation evidence to CSV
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

        # Calculate reconciliation pass and fail tallies
        passed_count = sum(
            row["status"] == "PASS" for row in evidence
        )
        failed_count = len(evidence) - passed_count

        # Output reconciliation summary metrics to stdout
        print("\nVENDOR-WISE MONTHLY RECONCILIATION")
        print("=" * 75)
        print(f"Vendor-month combinations: {len(evidence)}")
        print(f"Passed: {passed_count}")
        print(f"Failed: {failed_count}")
        print(f"Evidence: {OUTPUT_FILE}")

        # If any mismatches are found, display failed records and terminate with an error code
        if failed_count:
            print("\nMISMATCHES:")
            for row in evidence:
                if row["status"] == "FAIL":
                    print(row)

            raise SystemExit("VENDOR RECONCILIATION FAILED")

        print("\nALL VENDOR-MONTH TOTALS MATCH.")

    finally:
        # Guarantee session resources are cleaned up
        db.close()


if __name__ == "__main__":
    main()