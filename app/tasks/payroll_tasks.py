"""
Asynchronous Celery Background Tasks for Payroll Processing.

This module defines background worker tasks used to offload long-running or
computationally intensive payroll operations (such as batch salary calculations,
statutory deductions, and payslip generation) from the main FastAPI HTTP request
lifecycle. By executing asynchronously via Celery, the API can immediately return
a task ID to the client while tracking real-time execution progress.
"""

# Celery application instance, database session factory, and core payroll lifecycle service
from app.celery_app import celery_app
from app.database import SessionLocal
from app.services.payroll_lifecycle_service import process_payroll_run


@celery_app.task(
    bind=True,
    name="app.tasks.payroll_tasks.process_payroll_task",
)
def process_payroll_task(self, run_id: str):
    """
    Process an existing draft payroll run asynchronously in the background.

    Updates Celery task state metadata to report execution progress and delegates
    the transactional payroll computation to the lifecycle service layer.
    """
    # Report initial task start state and metadata to the Redis result backend
    self.update_state(
        state="PROGRESS",
        meta={
            "progress": 0,
            "message": "Starting payroll processing",
            "run_id": run_id,
        },
    )

    try:
        # Open an isolated database session scoped strictly to this background worker execution
        with SessionLocal() as db:
            payroll_run = process_payroll_run(db, run_id)

            # Extract summary metrics while the ORM session is still active
            result = {
                "run_id": payroll_run.run_id,
                "status": payroll_run.status,
                "employees_paid": payroll_run.employees_paid,
            }

        # Return final completion payload stored as the task result in Redis
        return {
            "progress": 100,
            "message": "Payroll processing completed",
            **result,
        }

    except Exception:
        # Re-raise unhandled exceptions so Celery marks the task state as FAILURE and records the traceback
        raise

@celery_app.task(
    bind=True,
    name="app.tasks.payroll_tasks.process_payroll_batch_task",
)
def process_payroll_batch_task(self, run_ids: list[str]):
    """
    Process multiple monthly payroll runs sequentially in the background.
    Reports progress after each completed payroll run.
    """
    if not run_ids:
        raise ValueError("At least one payroll run ID is required")

    total_runs = len(run_ids)
    completed_runs = []

    for index, run_id in enumerate(run_ids):
        self.update_state(
            state="PROGRESS",
            meta={
                "progress": int((index / total_runs) * 100),
                "message": f"Processing payroll run {index + 1} of {total_runs}",
                "current_run": run_id,
                "completed_runs": len(completed_runs),
                "total_runs": total_runs,
            },
        )

        with SessionLocal() as db:
            payroll_run = process_payroll_run(db, run_id)

            completed_runs.append({
                "run_id": payroll_run.run_id,
                "status": payroll_run.status,
                "employees_paid": payroll_run.employees_paid,
            })

    return {
        "progress": 100,
        "message": "All payroll runs processed successfully",
        "completed_runs": len(completed_runs),
        "total_runs": total_runs,
        "results": completed_runs,
    }