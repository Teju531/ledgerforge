# Standard library import for accessing environment variables
import os

# Celery distributed task queue application class
from celery import Celery

# Redis broker connection string used for task queuing (defaults to local Redis DB 0)
REDIS_URL = os.getenv(
    "CELERY_BROKER_URL",
    "redis://localhost:6379/0",
)

# Redis result backend connection string for storing task states and return values (defaults to local Redis DB 1)
REDIS_BACKEND_URL = os.getenv(
    "CELERY_RESULT_BACKEND",
    "redis://localhost:6379/1",
)

# Instantiate the primary Celery worker application and auto-register asynchronous payroll task modules
celery_app = Celery(
    "ledgerforge",
    broker=REDIS_URL,
    backend=REDIS_BACKEND_URL,
    include=["app.tasks.payroll_tasks"],
)

# Apply runtime configuration settings for task tracking, JSON serialization, and Indian Standard Time (IST)
celery_app.conf.update(
    # Report 'STARTED' state when a worker picks up a task (useful for monitoring long-running payroll batches)
    task_track_started=True,
    # Automatically purge stored task results from Redis after 24 hours (86,400 seconds)
    result_expires=86400,
    # Enforce safe JSON serialization for message payloads and task return values
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # Align scheduled/periodic tasks with Indian Standard Time while storing internal timestamps in UTC
    timezone="Asia/Kolkata",
    enable_utc=True,
)
