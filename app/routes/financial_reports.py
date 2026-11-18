
# Standard library imports
import json
import logging
import os
from datetime import date

# FastAPI imports
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder

# Redis client
import redis

# SQLAlchemy database session type
from sqlalchemy.orm import Session

# Local database session provider and role-based access control dependencies
from app.dependencies import get_db
from app.dependencies_auth import require_roles

# Existing Redis configuration
from app.celery_app import REDIS_URL

# Service layer operations generating financial statements
from app.services.financial_reports_service import (
    get_trial_balance,
    get_profit_loss,
    get_balance_sheet,
)

# Logging configuration
logger = logging.getLogger(__name__)

# Cache configuration
REPORT_CACHE_TTL = 300  # 5 minutes

# Use a separate environment variable if configured;
# otherwise reuse the existing Celery Redis connection.
REPORT_CACHE_REDIS_URL = os.getenv(
    "REPORT_CACHE_REDIS_URL",
    REDIS_URL,
)

# Create Redis client
redis_client = redis.Redis.from_url(
    REPORT_CACHE_REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
)


# Instantiate API router tagged for financial reporting endpoints
router = APIRouter(
    prefix="/reports",
    tags=["Financial Reports"],
)


def _get_profit_loss_cache_key(
    start_date: date,
    end_date: date,
    department_id: str | None,
) -> str:
    """
    Generate a unique cache key for each Profit and Loss report request.
    """
    department = department_id or "all"

    return (
        f"ledgerforge:reports:profit-loss:"
        f"{start_date.isoformat()}:"
        f"{end_date.isoformat()}:"
        f"{department}"
    )


@router.get("/trial-balance")
def trial_balance(
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("ADMIN", "HR")),
):
    """
    Generate the Trial Balance report covering a specified accounting period.

    Verifies debits equal credits across all postable leaf accounts in the Chart of Accounts.
    Restricted to ADMIN and HR users.
    """
    try:
        return get_trial_balance(db, start_date, end_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/profit-loss")
def profit_loss(
    start_date: date = Query(...),
    end_date: date = Query(...),
    department_id: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("ADMIN", "HR")),
):
    """
    Generate the Profit & Loss statement.

    Uses Redis caching to avoid repeating expensive database aggregations
    for identical report requests.

    Restricted to ADMIN and HR users.
    """
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date",
        )

    cache_key = _get_profit_loss_cache_key(
        start_date,
        end_date,
        department_id,
    )

    # Try retrieving the report from Redis
    try:
        cached_report = redis_client.get(cache_key)

        if cached_report is not None:
            logger.info("Profit and Loss report cache hit")
            return json.loads(cached_report)

    except redis.RedisError:
        logger.warning(
            "Redis unavailable while reading Profit and Loss cache",
            exc_info=True,
        )

    # Cache miss: generate the report using the database
    try:
        report = get_profit_loss(
            db,
            start_date,
            end_date,
            department_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Try storing the generated report in Redis
    try:
        serialized_report = json.dumps(
            jsonable_encoder(report)
        )

        redis_client.setex(
            cache_key,
            REPORT_CACHE_TTL,
            serialized_report,
        )

        logger.info("Profit and Loss report cached successfully")

    except redis.RedisError:
        logger.warning(
            "Redis unavailable while saving Profit and Loss cache",
            exc_info=True,
        )

    return report


@router.get("/balance-sheet")
def balance_sheet(
    as_of_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("ADMIN", "HR")),
):
    """
    Generate the Balance Sheet statement reflecting financial position as of a cutoff date.

    Summarizes cumulative assets, liabilities, and equity balances from posted general
    ledger journal entries. Restricted to ADMIN and HR users.
    """
    return get_balance_sheet(db, as_of_date)
