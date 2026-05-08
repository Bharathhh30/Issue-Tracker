"""Structured JSON logging for CloudWatch on ECS.

Configures the root logger with a JSON formatter so every log line is a
single JSON object that CloudWatch can parse, filter, and query natively.

Usage:
    from app.core.logging_config import setup_logging
    setup_logging()  # call once at startup in main.py lifespan

    import logging
    logger = logging.getLogger(__name__)
    logger.info("user registered", extra={"user_id": "..."})
"""

import contextvars
import logging
import sys

from pythonjsonlogger import jsonlogger

from app.config import settings

# Context var for request-scoped correlation ID
request_id_ctx: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id", default=None
)


class CloudWatchJsonFormatter(jsonlogger.JsonFormatter):
    """JSON formatter that injects service name, request_id, and level."""

    def add_fields(
        self,
        log_record: dict,
        record: logging.LogRecord,
        message_dict: dict,
    ) -> None:
        super().add_fields(log_record, record, message_dict)
        log_record["service"] = settings.SERVICE_NAME
        log_record["level"] = record.levelname
        log_record["logger"] = record.name
        # Inject correlation ID from context var if available
        rid = request_id_ctx.get()
        if rid:
            log_record["request_id"] = rid


def setup_logging() -> None:
    """Configure the root logger with JSON output to stdout."""
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    formatter = CloudWatchJsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s"
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(log_level)

    # Suppress noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
