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


# Initialize API router for triggering and polling asynchronous payroll background jobs
router = APIRouter(
    prefix="/payroll-jobs",
    tags=["Payroll Background Jobs"],
)


class PayrollBatchRequest(BaseModel):
    """
    Request payload schema for enqueuing a batch of payroll runs for background processing.

    Enforces that at least one payroll run identifier is provided before dispatching
    the task to the Celery broker.
    """
    run_ids: list[str] = Field(min_length=1)
@router.post("/", status_code=202)
def start_payroll_batch(
    request: PayrollBatchRequest,
    current_user: User = Depends(require_roles("HR", "ADMIN")),
):
    """
    Submit multiple monthly payroll runs for background processing.
    """
    task = process_payroll_batch_task.delay(request.run_ids)

    return {
        "job_id": task.id,
        "status": "QUEUED",
        "message": "Payroll batch submitted successfully",
        "total_runs": len(request.run_ids),
    }

@router.get("/{job_id}")
def get_payroll_job_status(
    job_id: str,
    current_user: User = Depends(require_roles("HR", "ADMIN")),
):
    """
    Retrieve the current status and progress of a background payroll job.
    """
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