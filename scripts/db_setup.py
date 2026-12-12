"""Database setup/migration/seed command for local and CI use.

Usage:
  python -m scripts.db_setup --migrate --seed --pipeline
  python -m scripts.db_setup --migrate --seed --database-url sqlite:///./data/aml.db
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from alembic.config import main as alembic_main

from aml_engine.core.config import get_config, reset_config
from aml_engine.database.connection import reset_engine, session_scope
from aml_engine.database.init import init_db
from aml_engine.database.models import CompanyModel, DetectionFindingModel, RiskAssessmentModel, TransactionModel


def _count(model) -> int:
    with session_scope() as s:
        return int(s.query(model).count())


def _run_alembic(args: list[str]) -> None:
    # Alembic reads env.py which resolves AML_DATABASE_URL; argv drives command.
    alembic_main(argv=["-c", "alembic.ini", *args])


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate/seed AML database")
    parser.add_argument("--database-url", help="Override AML_DATABASE_URL for this run")
    parser.add_argument("--migrate", action="store_true", help="Run alembic upgrade head")
    parser.add_argument("--init", action="store_true", help="Run SQLAlchemy init_db() (dev fallback)")
    parser.add_argument("--seed", action="store_true", help="Seed demo companies/transactions")
    parser.add_argument("--pipeline", action="store_true", help="Run detection pipeline after seed/migrate")
    parser.add_argument("--status", action="store_true", help="Print DB row counts/status JSON")
    args = parser.parse_args()

    if args.database_url:
        os.environ["AML_DATABASE_URL"] = args.database_url
        reset_config()
        reset_engine()

    cfg = get_config()
    if str(cfg.app.database_url).startswith("sqlite:///"):
        db_path = Path(str(cfg.app.database_url).replace("sqlite:///", "", 1))
        if not db_path.is_absolute():
            db_path = Path.cwd() / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

    did_action = False
    if args.migrate:
        _run_alembic(["upgrade", "head"])
        did_action = True
    if args.init:
        init_db()
        did_action = True
    if args.seed:
        from scripts.seed import main as seed_main
        seed_main()
        did_action = True
    if args.pipeline:
        from scripts.run_pipeline import main as pipeline_main
        pipeline_main(seed_if_empty=False)
        did_action = True

    if not did_action:
        # Safe default for local dev
        _run_alembic(["upgrade", "head"])
        from scripts.seed import main as seed_main
        seed_main()

    status = {
        "database_url": cfg.app.database_url,
        "companies": _count(CompanyModel),
        "transactions": _count(TransactionModel),
        "findings": _count(DetectionFindingModel),
        "risk_assessments": _count(RiskAssessmentModel),
    }
    if args.status or True:
        print(json.dumps(status, indent=2))


if __name__ == "__main__":
    main()
