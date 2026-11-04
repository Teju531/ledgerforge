# Standard library imports for path operations, CSV exports, secure token generation, system path, and dates
from pathlib import Path
import csv
import secrets
import sys
from datetime import datetime

# Third-party data analysis, environment configuration, cryptography, and SQLAlchemy modules
import pandas as pd
from dotenv import load_dotenv
from pwdlib import PasswordHash
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

# Resolve application root and ensure it is present on the Python module search path
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

# Local application ORM models
from app.models import User, Employee

# Load environment configuration from root .env file
load_dotenv(PROJECT_DIR / ".env")

import os

# Retrieve database connection string
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

# Define source seed CSV and output credentials artifact paths
CSV_PATH = PROJECT_DIR / "data" / "csv" / "users.csv"
CREDENTIALS_PATH = (
    PROJECT_DIR / "data" / "generated_user_credentials.csv"
)

# Establish database engine with keepalive ping and instantiate session maker
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# Initialize password hasher using recommended argon2/bcrypt algorithms via pwdlib
password_hasher = PasswordHash.recommended()


def load_users():
    """
    Ingest user records from a CSV file into the database.

    Validates schema requirements, enforces role constraints, verifies foreign key
    existence against active employees, upserts existing users, generates secure temporary
    passwords for newly created accounts, and exports initial plaintext credentials to disk.
    """
    # Guard against missing source seed data
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Users CSV not found: {CSV_PATH}")

    # Read user definitions from CSV
    df = pd.read_csv(CSV_PATH)

    # Validate that all required columns are present in the input file
    required = {
        "user_id",
        "employee_id",
        "username",
        "role",
        "is_active",
        "mfa_enabled",
        "created_at",
    }

    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing CSV columns: {sorted(missing)}")

    credentials = []
    inserted = 0
    updated = 0

    # Execute operations within an atomic transaction context block
    with SessionLocal.begin() as db:
        for record in df.to_dict(orient="records"):
            user_id = str(record["user_id"]).strip()
            employee_id = str(record["employee_id"]).strip()
            username = str(record["username"]).strip()
            role = str(record["role"]).strip().upper()

            # Enforce RBAC allowed role values
            if role not in {"ADMIN", "HR", "EMPLOYEE"}:
                raise ValueError(
                    f"Unsupported access role for {user_id}: {role}"
                )

            # Enforce foreign key referential integrity against the employees table
            employee = db.get(Employee, employee_id)
            if employee is None:
                raise ValueError(
                    f"Employee {employee_id} does not exist"
                )

            # Check if user already exists to perform update vs insert
            existing = db.get(User, user_id)

            if existing:
                # Ensure existing user is not inadvertently rebound to a different employee
                if existing.employee_id != employee_id:
                    raise ValueError(
                        f"Employee mismatch for existing user {user_id}"
                    )

                # Update mutable user attributes (preserves existing password hash)
                existing.username = username
                existing.role = role
                existing.is_active = (
                    str(record["is_active"]).strip().upper() == "Y"
                )
                existing.mfa_enabled = (
                    str(record["mfa_enabled"]).strip().upper() == "Y"
                )
                updated += 1
                continue

            # Generate a cryptographically secure 18-byte URL-safe temporary password for new accounts
            temporary_password = secrets.token_urlsafe(18)
            password_hash = password_hasher.hash(temporary_password)

            # Parse created timestamp into standard Python datetime
            created_value = pd.to_datetime(record["created_at"]).to_pydatetime()

            # Instantiate new User model
            user = User(
                user_id=user_id,
                employee_id=employee_id,
                username=username,
                password_hash=password_hash,
                role=role,
                is_active=(
                    str(record["is_active"]).strip().upper() == "Y"
                ),
                mfa_enabled=(
                    str(record["mfa_enabled"]).strip().upper() == "Y"
                ),
                created_at=created_value,
            )

            db.add(user)
            inserted += 1

            # Stage plaintext temporary credentials for export only if the account is active
            if user.is_active:
                credentials.append({
                    "user_id": user_id,
                    "username": username,
                    "temporary_password": temporary_password,
                })

    # Export generated initial credentials to a secure audit CSV for distribution
    if credentials:
        with CREDENTIALS_PATH.open(
            "w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "user_id",
                    "username",
                    "temporary_password",
                ],
            )
            writer.writeheader()
            writer.writerows(credentials)

    # Output execution summary metrics to stdout
    print("User seeding completed.")
    print(f"New users inserted: {inserted}")
    print(f"Existing users updated: {updated}")
    print(f"Active account credentials generated: {len(credentials)}")

    if credentials:
        print(f"Credentials file: {CREDENTIALS_PATH}")


if __name__ == "__main__":
    load_users()