# Standard library imports for high-precision financial arithmetic
from decimal import Decimal

# FastAPI routing, dependency injection, HTTP status exceptions, and query parameters
from fastapi import APIRouter, Depends, HTTPException, Query
# Pydantic schemas for data validation and response serialization
from pydantic import BaseModel, ConfigDict, Field
# SQLAlchemy query builder and database session type
from sqlalchemy import select
from sqlalchemy.orm import Session

# Local database session provider and role-based access control dependencies
from app.dependencies import get_db
from app.dependencies_auth import require_roles
# Domain ORM model for progressive income tax slabs
from app.models.tax_slab import TaxSlab


# Initialize FastAPI router for statutory tax slab administration
router = APIRouter(
    prefix="/tax",
    tags=["Tax Configuration"],
)


class TaxSlabUpdate(BaseModel):
    """Payload schema for partially updating an existing tax slab bracket."""
    lower_limit: Decimal | None = Field(default=None, ge=0)
    upper_limit: Decimal | None = Field(default=None, gt=0)
    tax_rate: Decimal | None = Field(default=None, ge=0, le=100)
    is_active: bool | None = None


class TaxSlabResponse(BaseModel):
    """Response payload schema for serializing tax slab brackets."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    financial_year: str
    tax_regime: str
    lower_limit: Decimal
    upper_limit: Decimal | None
    tax_rate: Decimal
    is_active: bool


@router.get("/slabs", response_model=list[TaxSlabResponse])
def list_tax_slabs(
    financial_year: str = Query(...),
    tax_regime: str = Query(default="NEW"),
    current_user=Depends(require_roles("ADMIN", "HR")),
    db: Session = Depends(get_db),
):
    """
    Retrieve all income tax slabs for a given financial year and tax regime.

    Accessible to ADMIN and HR users. Results are sorted ascending by lower_limit.
    """
    statement = (
        select(TaxSlab)
        .where(
            TaxSlab.financial_year == financial_year,
            TaxSlab.tax_regime == tax_regime.upper(),
        )
        .order_by(TaxSlab.lower_limit)
    )

    return db.scalars(statement).all()


@router.patch("/slabs/{slab_id}", response_model=TaxSlabResponse)
def update_tax_slab(
    slab_id: int,
    payload: TaxSlabUpdate,
    current_user=Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    """
    Update an existing tax slab's boundaries, marginal rate, or active status.

    Restricted to ADMIN role. Enforces boundary validation, rate range checks,
    and prevents boundary overlaps with other active slabs in the same FY and regime.
    """
    slab = db.get(TaxSlab, slab_id)

    # Reject if target slab record does not exist
    if slab is None:
        raise HTTPException(
            status_code=404,
            detail="Tax slab not found",
        )

    # Extract only explicitly provided update fields
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one field to update",
        )

    # Determine post-update state for range and overlap verification
    lower_limit = updates.get("lower_limit", slab.lower_limit)
    upper_limit = updates.get("upper_limit", slab.upper_limit)
    tax_rate = updates.get("tax_rate", slab.tax_rate)
    is_active = updates.get("is_active", slab.is_active)

    # Enforce logical boundary validity (upper limit must strictly exceed lower limit)
    if upper_limit is not None and upper_limit <= lower_limit:
        raise HTTPException(
            status_code=422,
            detail="Upper limit must be greater than lower limit",
        )

    # Enforce percentage boundary constraint
    if tax_rate < 0 or tax_rate > 100:
        raise HTTPException(
            status_code=422,
            detail="Tax rate must be between 0 and 100",
        )

    # If the slab remains/becomes active, ensure it does not overlap another active bracket
    if is_active:
        existing_slabs = db.scalars(
            select(TaxSlab).where(
                TaxSlab.financial_year == slab.financial_year,
                TaxSlab.tax_regime == slab.tax_regime,
                TaxSlab.is_active.is_(True),
                TaxSlab.id != slab.id,
            )
        ).all()

        for existing in existing_slabs:
            existing_upper = existing.upper_limit

            # Overlap condition across bounded and open-ended ranges
            overlaps = (
                upper_limit is None
                or existing.lower_limit < upper_limit
            ) and (
                existing_upper is None
                or lower_limit < existing_upper
            )

            if overlaps:
                raise HTTPException(
                    status_code=422,
                    detail="The updated tax slab overlaps another active slab",
                )

    # Apply updates to ORM entity
    for field, value in updates.items():
        setattr(slab, field, value)

    db.commit()
    db.refresh(slab)

    return slab