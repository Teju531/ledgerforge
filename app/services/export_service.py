"""
Tabular Data Export Utilities (CSV & Excel).

Provides helper functions to normalize Python/database types (dates, timestamps,
and high-precision Decimals) and generate downloadable FastAPI StreamingResponse
objects in either `.csv` or `.xlsx` format.
"""

# Standard library imports for CSV formatting, temporal types, exact decimals, and in-memory streams
import csv
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO, StringIO
from typing import Iterable

# FastAPI HTTP exceptions, streaming responses, and OpenPyXL Excel workbook builder
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from openpyxl import Workbook


def serialize_value(value):
    """
    Convert database and Python-native values into CSV/Excel export-friendly primitives.

    Formats date/datetime instances as ISO-8601 strings and converts Decimal amounts
    to standard floats so spreadsheet engines render them as numeric cells.
    """
    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return float(value)

    return value


def create_export_response(
    rows: Iterable[dict],
    filename: str,
    export_format: str,
):
    """
    Build a downloadable FastAPI StreamingResponse in either CSV or Excel (.xlsx) format.

    Args:
        rows: An iterable of dictionary records representing tabular rows.
        filename: Base filename (without extension) for the Content-Disposition header.
        export_format: Target output format ('csv' or 'xlsx', case-insensitive).

    Returns:
        StreamingResponse configured with appropriate MIME types and attachment headers.
    """
    export_format = export_format.lower()

    # Validate supported export formats before materializing the row dataset
    if export_format not in {"csv", "xlsx"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid format. Choose csv or xlsx.",
        )

    # Materialize iterable to inspect headers and allow multiple passes if needed
    rows = list(rows)

    # Infer column header order from the keys of the first record
    if not rows:
        columns = []
    else:
        columns = list(rows[0].keys())

    # Stream CSV output incrementally using an in-memory StringIO buffer
    if export_format == "csv":

        def generate_csv():
            buffer = StringIO()
            writer = csv.DictWriter(
                buffer,
                fieldnames=columns,
                extrasaction="ignore",
            )

            # Write header row and flush buffer
            writer.writeheader()
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate(0)

            # Serialize and stream each data row one by one to keep memory footprint low
            for row in rows:
                writer.writerow({
                    key: serialize_value(value)
                    for key, value in row.items()
                })
                yield buffer.getvalue()
                buffer.seek(0)
                buffer.truncate(0)

        return StreamingResponse(
            generate_csv(),
            media_type="text/csv",
            headers={
                "Content-Disposition":
                    f'attachment; filename="{filename}.csv"'
            },
        )

    # Construct an Excel (.xlsx) workbook in write-only mode for memory efficiency
    workbook = Workbook(write_only=True)
    worksheet = workbook.create_sheet(title="Export")

    # Populate header row and append serialized values aligned to column order
    if columns:
        worksheet.append(columns)

        for row in rows:
            worksheet.append([
                serialize_value(row.get(column))
                for column in columns
            ])

    # Save workbook binary stream into BytesIO and rewind cursor for streaming
    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}.xlsx"'
        },
    )