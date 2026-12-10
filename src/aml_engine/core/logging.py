import logging
import os

import structlog


def configure_logging() -> None:
    level_name = os.getenv("AML_LOG_LEVEL", "INFO").upper()
    if os.getenv("AML_ENV", "").lower() == "production" and not os.getenv("AML_LOG_LEVEL"):
        level_name = "INFO"
    if os.getenv("AML_ENV", "").lower() == "development" and not os.getenv("AML_LOG_LEVEL"):
        level_name = "DEBUG"
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(level=level, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )
