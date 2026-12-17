import logging
import os

import structlog


def _level(level_name: str | None = None) -> int:
    # Explicit arg wins; then env override; then central config; then env-aware default.
    name = level_name or os.getenv("AML_LOG_LEVEL")
    if not name:
        try:
            from aml_engine.core.config import get_config

            cfg = get_config()
            name = cfg.observability.log_level or ("INFO" if cfg.app.env.lower() == "production" else "DEBUG")
        except Exception:
            env = os.getenv("AML_ENV", "development").lower()
            name = "INFO" if env == "production" else "DEBUG"
    return getattr(logging, str(name).upper(), logging.INFO)


def configure_logging(level_name: str | None = None) -> None:
    level = _level(level_name)
    logging.basicConfig(level=level, format="%(message)s", force=True)
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )
