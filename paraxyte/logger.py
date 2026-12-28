"""The one shared logger, and `report_error()` for errors nobody expected."""
from __future__ import annotations

from haashi.utility import JsonlErrorLogger, Logger

from paraxyte.config.settings import home

logger = Logger(name="paraxyte")


def report_error(message: str, exc: BaseException, context: str = "") -> None:
    """Logs it and keeps the traceback on disk. Never raises: reporting must not hide the first error."""
    logger.error(message)
    try:
        JsonlErrorLogger(home() / "logs").log_error(exc, context=context)
    except Exception as failure:
        logger.warning("the error could not be saved: %s", failure)
