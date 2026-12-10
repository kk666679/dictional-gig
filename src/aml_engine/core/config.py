from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml


@dataclass
class AppSection:
    name: str = "aml-transaction-intelligence"
    env: str = "development"
    database_url: str = "sqlite:///./data/aml.db"


@dataclass
class DetectionSection:
    velocity_window_hours: int = 24
    velocity_amount_threshold: float = 5000
    velocity_count_threshold: int = 10
    purpose_business_map: dict[str, list[str]] = field(default_factory=dict)
    required_documentation: list[str] = field(default_factory=lambda: ["transaction_reference", "transaction_purpose"])


@dataclass
class RiskSection:
    weights_file: str = "configs/risk_weights.yaml"


@dataclass
class ReportingSection:
    output_dir: str = "data/reports"


@dataclass
class SecuritySection:
    metrics_allowlist: list[str] = field(default_factory=lambda: ["127.0.0.1", "::1", "10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.20.", "172.21.", "172.22.", "172.23.", "172.24.", "172.25.", "172.26.", "172.27.", "172.28.", "172.29.", "172.30.", "172.31.", "192.168."])
    require_strong_jwt_secret: bool = False


@dataclass
class AppConfig:
    app: AppSection = field(default_factory=AppSection)
    detection: DetectionSection = field(default_factory=DetectionSection)
    risk: RiskSection = field(default_factory=RiskSection)
    reporting: ReportingSection = field(default_factory=ReportingSection)
    security: SecuritySection = field(default_factory=SecuritySection)
    base_dir: Path = field(default_factory=lambda: Path.cwd())


def _load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}


def validate_runtime_security() -> list[str]:
    issues: list[str] = []
    secret = os.getenv("AML_JWT_SECRET", "change-me")
    env = os.getenv("AML_ENV", "development").lower()
    if env == "production":
        if secret == "change-me" or len(secret) < 32:
            issues.append("AML_JWT_SECRET must be set to a strong random value (>=32 chars) in production.")
        if os.getenv("AML_DATABASE_URL", "").startswith("sqlite"):
            issues.append("AML_DATABASE_URL should point to managed PostgreSQL in production.")
    return issues


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    base = Path(os.getenv("AML_CONFIG_DIR", "configs"))
    raw = _load_yaml(base / "settings.yaml")
    sec = raw.get("security", {})
    cfg = AppConfig(
        app=AppSection(**raw.get("app", {})),
        detection=DetectionSection(**raw.get("detection", {})),
        risk=RiskSection(**raw.get("risk", {})),
        reporting=ReportingSection(**raw.get("reporting", {})),
        security=SecuritySection(**sec),
        base_dir=Path.cwd(),
    )
    cfg.app.database_url = os.getenv("AML_DATABASE_URL", cfg.app.database_url)
    cfg.app.env = os.getenv("AML_ENV", cfg.app.env)
    allow = os.getenv("AML_METRICS_ALLOWLIST")
    if allow:
        cfg.security.metrics_allowlist = [x.strip() for x in allow.split(",") if x.strip()]

    # Serverless (Vercel) filesystem is read-only except /tmp.
    if os.getenv("VERCEL"):
        if cfg.app.database_url.startswith("sqlite"):
            cfg.app.database_url = os.getenv("AML_DATABASE_URL", "sqlite:////tmp/aml.db")
        if not os.path.isabs(cfg.reporting.output_dir):
            cfg.reporting.output_dir = "/tmp/reports"
    return cfg
