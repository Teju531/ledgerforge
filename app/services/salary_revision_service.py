'''THIS FILE IS USED FOR MANAGING SALARY REVISIONS AND STRUCTURES IN THE SYSTEM.
IT PROVIDES FUNCTIONS TO CREATE SALARY REVISIONS, UPDATE SALARY STRUCTURES, AND ENSURE DATA INTEGRITY DURING THE REVISION PROCESS.'''
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Employee,
    SalaryComponent,
    SalaryRevision,
    SalaryStructure,
)


def revise_salary(
    db: Session,
    employee_id: str,
    effective_date: date,
    revision_reason: str,
    new_annual_fixed: Decimal,
    component_amounts: dict[str, Decimal],
    approved_by: str | None = None,
) -> SalaryRevision:
    """Create a salary revision while preserving salary history."""

    if new_annual_fixed <= Decimal("0"):
        raise ValueError("Annual fixed salary must be positive")

    if not revision_reason.strip():
        raise ValueError("Revision reason is required")

    if not component_amounts:
        raise ValueError("At least one component amount is required")

    # Normalize and validate all monetary amounts.
    normalized_amounts = {
        component_id: Decimal(str(amount))
        for component_id, amount in component_amounts.items()
    }

    if any(
        not amount.is_finite() or amount < Decimal("0")
        for amount in normalized_amounts.values()
    ):
        raise ValueError("Component amounts must be finite and non-negative")

    employee = db.get(Employee, employee_id)
    if employee is None:
        raise ValueError(f"Employee {employee_id} not found")

    latest_revision = db.scalar(
        select(SalaryRevision)
        .where(SalaryRevision.employee_id == employee_id)
        .order_by(SalaryRevision.effective_from.desc())
        .limit(1)
    )

    if latest_revision and effective_date <= latest_revision.effective_from:
        raise ValueError(
            "Revision date must be later than the latest salary revision"
        )

    # Verify component IDs before changing existing salary rows.
    components = {}
    for component_id, amount in normalized_amounts.items():
        component = db.get(SalaryComponent, component_id)

        if component is None:
            raise ValueError(f"Component {component_id} not found")

        components[component_id] = (component, amount)

    previous_salary = (
        latest_revision.new_annual_fixed if latest_revision else None
    )

    pct_change = None
    if previous_salary is not None and previous_salary != 0:
        pct_change = (
            (new_annual_fixed - previous_salary)
            / previous_salary
            * Decimal("100")
        ).quantize(Decimal("0.01"))

    revision = SalaryRevision(
        revision_id=f"SR{uuid4().hex[:18]}",
        employee_id=employee_id,
        effective_from=effective_date,
        revision_reason=revision_reason.strip(),
        previous_annual_fixed=previous_salary,
        new_annual_fixed=new_annual_fixed,
        pct_change=pct_change,
        role_id_after=None,
        approved_by=approved_by,
        created_at=datetime.now(),
    )

    db.add(revision)
    db.flush()

    # Close old salary structures the day before the new revision.
    overlapping = db.scalars(
        select(SalaryStructure).where(
            SalaryStructure.employee_id == employee_id,
            SalaryStructure.effective_from < effective_date,
            (
                SalaryStructure.effective_to.is_(None)
                | (SalaryStructure.effective_to >= effective_date)
            ),
        )
    ).all()

    for structure in overlapping:
        structure.effective_to = effective_date - timedelta(days=1)

    # Create the new salary component rows.
    for component_id, (component, amount) in components.items():
        db.add(
            SalaryStructure(
                structure_id=f"SS{uuid4().hex[:18]}",
                employee_id=employee_id,
                component_id=component_id,
                component_name=component.component_name,
                component_type=component.component_type,
                monthly_amount=amount,
                effective_from=effective_date,
                effective_to=None,
                revision_id=revision.revision_id,
            )
        )

    # The caller is responsible for committing or rolling back.
    return revision
