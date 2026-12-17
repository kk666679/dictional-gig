# AML Transaction Intelligence - DB tooling

This repo uses **SQLAlchemy + Alembic** as the runtime source of truth.
A **Prisma schema** is included for Node/TS client workflows and schema visibility.

## Prisma (configured, v7.10.1)
- Schema: `prisma/schema.prisma` (aligned to SQLAlchemy models)
- Config: `prisma.config.ts` (Prisma 7 config; datasource URL comes from env)
- Datasource env: `PRISMA_DATABASE_URL` (new Prisma DB target)
  - Local default: `postgresql://aml:aml@127.0.0.1:5432/aml_prisma?schema=public`
- Runtime app DB (Alembic): `AML_DATABASE_URL` (kept separate by design)

Commands:
- `npm install` (installs pinned `prisma@7.10.1` / `@prisma/client@7.10.1`)
- `npx prisma@7.10.1 validate`
- `npx prisma@7.10.1 generate`
- `npx prisma@7.10.1 db pull`

Note: PostgreSQL + pgvector/pgai extensions are managed by Alembic migration
`0004_pgai_vector.py` (vector column/index + best-effort `ai`/`pgai` enablement).

## Alembic / app DB (authoritative)
- Migrate/seed: `python -m scripts.db_setup --migrate --seed --pipeline --status`
- Status check: `python -m scripts.db_setup --status`
- New local Postgres DB (created): `aml_prisma` (migrated + seeded)
