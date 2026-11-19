# Pydantic validation models and field constraints
from pydantic import BaseModel, Field
# FastAPI routing, dependency injection, and HTTP status exception primitives
from fastapi import APIRouter, Depends, HTTPException
# Celery task result wrapper for inspecting asynchronous job statuses and metadata
from celery.result import AsyncResult

# Application Celery worker instance, RBAC guard dependency, User model, and batch payroll task
from app.celery_app import celery_app
from app.dependencies_auth import require_roles
from app.models.user import User
from app.tasks.payroll_tasks import process_payroll_batch_task
from app.models.payroll import PayrollRun

import time

from app.database import SessionLocal
from app.services.payroll_lifecycle_service import process_payroll_run
import os

# Initialize API router for triggering and polling asynchronous payroll background jobs
router = APIRouter(
    prefix="/payroll-jobs",
    tags=["Payroll Background Jobs"],
)


@router.get("/runs")
def list_payroll_runs(
    current_user: User = Depends(require_roles("HR", "ADMIN")),
):
    """List payroll runs and their statuses."""
    with SessionLocal() as db:
        runs = (
            db.query(PayrollRun)
            .order_by(PayrollRun.period_start.desc())
            .all()
        )

        return [
            {
                "run_id": run.run_id,
                "period_start": run.period_start,
                "period_end": run.period_end,
                "status": run.status,
                "employees_paid": run.employees_paid,
            }
            for run in runs
        ]


class PayrollBatchRequest(BaseModel):
    """
    Request payload schema for enqueuing a batch of payroll runs for background processing.

    Enforces that at least one payroll run identifier is provided before dispatching
    the task to the Celery broker.
    """
    run_ids: list[str] = Field(min_length=1)
def _process_batch_traditionally(run_ids: list[str]):
    """Process payroll runs directly when a Celery worker is unavailable."""
    completed_runs = []

    for run_id in run_ids:
        with SessionLocal() as db:
            payroll_run = process_payroll_run(db, run_id)

            completed_runs.append({
                "run_id": payroll_run.run_id,
                "status": payroll_run.status,
                "employees_paid": payroll_run.employees_paid,
            })

    return completed_runs



@router.post("/", status_code=202)
def start_payroll_batch(
    request: PayrollBatchRequest,
    current_user: User = Depends(require_roles("HR", "ADMIN")),
):
    """
    Use traditional processing on Render.
    Use Celery normally on local and other environments.
    """
    render_fallback = os.getenv(
        "RENDER_CELERY_FALLBACK", ""
    ).lower() == "true"

    # Render/evaluator: process directly without Redis or Celery.
    if render_fallback:
        results = _process_batch_traditionally(request.run_ids)

        return {
            "job_id": None,
            "status": "COMPLETED",
            "message": "Payroll processed using traditional processing",
            "total_runs": len(request.run_ids),
            "processing_method": "TRADITIONAL",
            "results": results,
        }

    # Local: submit the job to Celery.
    try:
        task = process_payroll_batch_task.delay(request.run_ids)
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Unable to submit payroll batch to Celery",
        )

    return {
        "job_id": task.id,
        "status": "QUEUED",
        "message": "Payroll batch submitted successfully",
        "total_runs": len(request.run_ids),
        "processing_method": "CELERY",
    }



@router.get("/{job_id}")
def get_payroll_job_status(
    job_id: str,
    current_user: User = Depends(require_roles("HR", "ADMIN")),
):
    """
    Retrieve Celery job status locally.
    Render uses synchronous traditional processing instead.
    """
    render_fallback = os.getenv(
        "RENDER_CELERY_FALLBACK", ""
    ).lower() == "true"

    if render_fallback:
        raise HTTPException(
            status_code=400,
            detail="Render uses traditional processing. Check the POST response for the completed payroll results.",
        )

    task_result = AsyncResult(job_id, app=celery_app)

    response = {
        "job_id": job_id,
        "status": task_result.status,
    }

    if task_result.status == "PROGRESS":
        response["progress"] = task_result.info
    elif task_result.status == "SUCCESS":
        response["progress"] = 100
        response["result"] = task_result.result
    elif task_result.status == "FAILURE":
        response["message"] = "Payroll processing failed"
    elif task_result.status == "PENDING":
        response["message"] = "Job is queued or has not been found"

    return response
