"""
Unit Tests for Asynchronous Payroll Celery Background Tasks.

Verifies the behavior of the Celery task wrapper (`process_payroll_task`) in isolation
by mocking out database sessions (`SessionLocal`) and the core lifecycle service
(`process_payroll_run`). Ensures proper delegation, result formatting, progress tracking,
and exception propagation without requiring a live Redis broker or database connection.
"""

# Standard library utilities for lightweight mock objects and test doubles
from types import SimpleNamespace
from unittest.mock import MagicMock

# Pytest testing framework
import pytest

# Target Celery tasks module under test
from app.tasks import payroll_tasks


def test_background_payroll_success(monkeypatch):
    """
    Verify that the background task opens a database session, delegates computation
    to `process_payroll_run`, and returns a 100% completion summary dictionary.
    """
    # Create mock database session supporting context manager (`with SessionLocal() as db:`)
    fake_db = MagicMock()
    fake_session = MagicMock()
    fake_session.__enter__.return_value = fake_db

    # Patch SessionLocal inside the task module to return the mock context manager
    monkeypatch.setattr(
        payroll_tasks,
        "SessionLocal",
        lambda: fake_session,
    )

    # Simulate a processed PayrollRun ORM return object
    fake_run = SimpleNamespace(
        run_id="TEST-RUN-001",
        status="PROCESSED",
        employees_paid=10,
    )

    process_mock = MagicMock(return_value=fake_run)

    # Patch the underlying payroll processing service function
    monkeypatch.setattr(
        payroll_tasks,
        "process_payroll_run",
        process_mock,
    )

    # Execute the task locally with a real task ID via `.apply()` without sending to Redis
    result = payroll_tasks.process_payroll_task.apply(
        args=["TEST-RUN-001"],
        task_id="test-success-001",
        throw=True,
    ).get()

    # Assert the service layer received the exact session instance and run ID
    process_mock.assert_called_once_with(
        fake_db,
        "TEST-RUN-001",
    )

    # Assert returned task payload structure and completion metrics
    assert result["run_id"] == "TEST-RUN-001"
    assert result["status"] == "PROCESSED"
    assert result["employees_paid"] == 10
    assert result["progress"] == 100


def test_background_payroll_failure(monkeypatch):
    """
    Verify that unhandled exceptions raised by the payroll service layer
    propagate cleanly out of the Celery task so Celery can mark it as FAILURE.
    """
    # Configure mock context manager session
    fake_session = MagicMock()
    fake_session.__enter__.return_value = MagicMock()

    monkeypatch.setattr(
        payroll_tasks,
        "SessionLocal",
        lambda: fake_session,
    )

    # Simulate a domain validation failure (e.g., invalid or missing payroll run ID)
    monkeypatch.setattr(
        payroll_tasks,
        "process_payroll_run",
        MagicMock(side_effect=ValueError("Payroll run not found")),
    )

    # Assert the ValueError bubbles up unmodified when executed locally via `.apply()`
    with pytest.raises(ValueError, match="Payroll run not found"):
        payroll_tasks.process_payroll_task.apply(
            args=["INVALID-RUN"],
            task_id="test-failure-001",
            throw=True,
        )


def test_background_payroll_batch_success(monkeypatch):
    """
    Verify that the batch payroll Celery task iterates through a list of run IDs,
    processes each sequentially via `process_payroll_run`, and returns aggregated
    completion metrics (progress=100, completed_runs, total_runs, and per-run results).
    """
    # Configure mock database session context manager (`with SessionLocal() as db:`)
    fake_session = MagicMock()
    fake_session.__enter__.return_value = MagicMock()

    monkeypatch.setattr(
        payroll_tasks,
        "SessionLocal",
        lambda: fake_session,
    )

    # Simulate sequential return objects for two distinct payroll runs
    fake_runs = [
        SimpleNamespace(
            run_id="TEST-RUN-001",
            status="PROCESSED",
            employees_paid=10,
        ),
        SimpleNamespace(
            run_id="TEST-RUN-002",
            status="PROCESSED",
            employees_paid=12,
        ),
    ]

    process_mock = MagicMock(side_effect=fake_runs)

    # Patch the underlying payroll processing service function
    monkeypatch.setattr(
        payroll_tasks,
        "process_payroll_run",
        process_mock,
    )

    # Execute the batch task synchronously via `.apply()` with a real test task ID
    result = payroll_tasks.process_payroll_batch_task.apply(
        args=[["TEST-RUN-001", "TEST-RUN-002"]],
        task_id="test-batch-success-001",
        throw=True,
    ).get()

    # Assert batch summary metrics and confirm the service was invoked once per run ID
    assert result["progress"] == 100
    assert result["completed_runs"] == 2
    assert result["total_runs"] == 2
    assert len(result["results"]) == 2
    assert process_mock.call_count == 2


def test_background_payroll_batch_empty_list():
    """
    Verify that passing an empty list of run IDs to the batch payroll task
    immediately raises a ValueError guard before opening any database sessions.
    """
    # Assert ValueError is raised when executed locally with an empty batch payload
    with pytest.raises(ValueError, match="At least one payroll run ID"):
        payroll_tasks.process_payroll_batch_task.apply(
            args=[[]],
            task_id="test-batch-empty-001",
            throw=True,
        )