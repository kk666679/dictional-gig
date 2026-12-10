# Operations

## Production checklist
- Set strong `AML_JWT_SECRET` (>=32 chars) and rotate via secret manager.
- Set `AML_ENV=production`; enable TLS at reverse proxy/load balancer.
- Use managed Postgres + backups/PITR; keep audit logs append-only.
- Restrict `/metrics` to internal networks (`AML_METRICS_ALLOWLIST`, default internal-only in prod).
- Run workers separately from API; monitor queue depth and failures.
- Configure S3/object lock for evidence where required.

## Multi-tenancy / RBAC / RLS
- RBAC: endpoint role guards (`analyst`, `compliance_officer`, `admin`).
- Multi-tenancy hook: API accepts `X-Org-Id` and returns it; default single-tenant.
- PostgreSQL RLS: recommended for production multi-tenant deployments; see migration/DBA notes (enable RLS policies per org_id column when multi-tenant schema is activated).

## Backups and DR
- Daily DB snapshots + PITR; verify restore quarterly.
- Retain `audit_logs` and STR artifacts per policy (>=7 years where applicable).
- Store evidence in versioned object storage; export audit JSONL for immutable archive.

## SOC 2 evidence pointers
- Access control: JWT/RBAC, audit logs, change history.
- Monitoring: Prometheus metrics, structured logs, alerting.
- Change management: git history, tests, review checklist.
- Data protection: TLS, secret management, backups, least privilege.
