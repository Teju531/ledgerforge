"""
Structured JSON Logging Configuration for FastAPI, Uvicorn, and Celery.

Configures the Python root logger and Uvicorn's ASGI server loggers (`uvicorn`,
`uvicorn.error`, `uvicorn.access`) to emit single-line JSON records to standard
output/error. Centralizes log formatting so HTTP access logs, server lifecycle events,
and application logs share a uniform schema compatible with log aggregation pipelines.
"""

# Standard library imports for JSON serialization, logging hooks, and UTC timestamps
import json
import logging
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):
    """
    Custom logging formatter that serializes LogRecord instances into JSON strings.

    Includes ISO-8601 UTC timestamps, log severity level, logger name, formatted message,
    and full stack trace details when exceptions are captured.
    """

    def format(self, record):
        # Construct core structured log fields
        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created, timezone.utc
            ).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Attach formatted traceback string if an exception was logged
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)


def configure_logging():
    """
    Initialize the root logger and override Uvicorn loggers with JSON formatting at INFO level.

    Clears pre-existing handlers and disables propagation on Uvicorn loggers to prevent
    duplicate log lines or mixed plain-text/JSON console output.
    """
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())

    # Configure the root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Configure Uvicorn loggers so server startup and HTTP access logs use JSON format
    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(logger_name)
        logger.handlers.clear()
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        # Prevent records from bubbling up to the root logger and logging twice
        logger.propagate = False