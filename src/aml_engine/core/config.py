from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from functools import lru_cache
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
from typing import Any, TypeVar

import yaml

try:
    from dotenv import load_dotenv as _load_dotenv
except Exception:  # pragma: no cover
    _load_dotenv = None


def _load_local_env() -> None:
    """Load .env for local/dev runs (no-op if python-dotenv unavailable).

    Does not override existing process env vars.
    """
    if _load_dotenv is None:
        return
    root = Path(__file__).resolve().parents[3]
    for candidate in (root / '.env', Path.cwd() / '.env'):
        if candidate.exists():
            _load_dotenv(candidate, override=False)
            break


_load_local_env()



# ----------------------------- helpers ---------------------------------

def _env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    val = os.getenv(name)
    return int(val) if val not in (None, "") else default


def _env_float(name: str, default: float) -> float:
    val = os.getenv(name)
    return float(val) if val not in (None, "") else default


def _env_csv(name: str, default: list[str]) -> list[str]:
    val = os.getenv(name)
    if val is None:
        return list(default)
    return [x.strip() for x in val.split(",") if x.strip()]


T = TypeVar("T")


def _build(cls: type[T], raw: dict[str, Any] | None) -> T:
    data = raw or {}
    if not isinstance(data, dict):
        data = {}
    allowed = {f.name for f in fields(cls)}
    filtered = {k: v for k, v in data.items() if k in allowed}
    return cls(**filtered)  # type: ignore[arg-type]


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def resolve_project_path(value: str | Path, *, base_dir: Path | None = None) -> Path:
    """Resolve relative application paths from the repository root, not the process CWD."""
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = (base_dir or _REPO_ROOT) / path
    return path.resolve()


def resolve_database_url(url: str, *, base_dir: Path | None = None) -> str:
    """Anchor relative SQLite database paths to the project root."""
    from sqlalchemy.engine import make_url

    parsed = make_url(url)
    if not parsed.drivername.startswith("sqlite") or not parsed.database:
        return url
    if parsed.database == ":memory:" or parsed.database.startswith("file:"):
        return url

    database_path = Path(parsed.database).expanduser()
    if not database_path.is_absolute():
        database_path = (base_dir or _REPO_ROOT) / database_path
    return parsed.set(database=database_path.resolve().as_posix()).render_as_string(hide_password=False)


# ----------------------------- sections --------------------------------

@dataclass
class AppSection:
    name: str = "aml-transaction-intelligence"
    env: str = "development"
    database_url: str = "sqlite:///./data/aml.db"
    async_database_url: str = ""
    default_org: str = "default"
    jwt_ttl_seconds: int = 3600


@dataclass
class AuthSection:
    jwt_alg: str = "HS256"
    jwt_ttl_seconds: int = 3600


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
    jwt_secret: str = "dev-secret-change-in-production-min-32-chars"
    jwt_algorithm: str = "HS256"
    metrics_allowlist: list[str] = field(
        default_factory=lambda: [
            "127.0.0.1",
            "::1",
            "10.",
            "172.16.",
            "172.17.",
            "172.18.",
            "172.19.",
            "172.20.",
            "172.21.",
            "172.22.",
            "172.23.",
            "172.24.",
            "172.25.",
            "172.26.",
            "172.27.",
            "172.28.",
            "172.29.",
            "172.30.",
            "172.31.",
            "192.168.",
        ]
    )
    metrics_public: bool = False
    require_strong_jwt_secret: bool = False
    strict_security: bool = False


@dataclass
class PIISection:
    enabled: bool = True
    use_presidio: bool = True
    placeholder_template: str = "<{entity_type}>"


@dataclass
class LLMSection:
    enabled: bool = False
    provider: str = "litellm"  # litellm | openai | project_ai_gateway | deterministic
    model: str = "gpt-4o-mini"
    timeout_seconds: float = 20.0
    max_tokens: int = 600
    redact_pii: bool = True
    block_on_pii: bool = False
    allow_provider_fallback: bool = False
    allowed_providers: list[str] = field(default_factory=lambda: ["deterministic", "litellm", "openai", "project_ai_gateway"])
    api_base: str = ""  # OpenAI-compatible Project AI Gateway base URL
    api_key_env: str = ""  # env var name holding key/token (PROJECT_AI_GATEWAY_API_KEY)
    gateway_user: str = ""
    gateway_tags: list[str] = field(default_factory=list)
    system_prompt: str = (
        "You are an AML compliance assistant. Be factual, cite evidence IDs/rule IDs, "
        "and never make a legal determination of guilt or wrongdoing."
    )


@dataclass
class RedisSection:
    url: str = "redis://localhost:6379/0"


@dataclass
class StorageSection:
    s3_enabled: bool = False
    s3_bucket: str = "aml-evidence"
    s3_region: str = "ap-southeast-1"
    endpoint_url: str = ""
    s3_endpoint_url: str = ""  # YAML alias


@dataclass
class EmbeddingSection:
    provider: str = "deterministic"  # deterministic | openai | sentence-transformers | ollama
    dim: int = 384
    model: str = ""

@dataclass
class RAGSection:
    enabled: bool = True
    top_k: int = 5
    chunk_size: int = 500
    chunk_overlap: int = 80
    rerank_enabled: bool = True
    max_context_chars: int = 6000
    use_llm: bool = False


@dataclass
class NotificationsSection:
    webhook_url: str = ""
    slack_webhook_url: str = ""
    teams_webhook_url: str = ""


@dataclass
class ObservabilitySection:
    log_level: str = ""  # default derived from env


@dataclass
class WorkerSection:
    redis_url: str = "redis://localhost:6379/0"


@dataclass
class GraphSection:
    """Blueprint Layer 0: knowledge graph substrate (adapters added incrementally)."""

    enabled: bool = False
    provider: str = "database"  # database | memory | neo4j | neptune | kuzu
    uri: str = ""
    database: str = ""
    username: str = ""
    password: str = ""
    evidence_max_nodes: int = 200
    evidence_max_edges: int = 500
    evidence_max_hops: int = 3


@dataclass
class AgenticSection:
    """Feature flags for agentic MCP primitives and multi-agent orchestration."""

    primitives_enabled: bool = False
    orchestration_enabled: bool = False
    require_action_log: bool = True
    max_tool_steps_per_task: int = 30


@dataclass
class MiniMaxH3Section:
    """Local MiniMax-H3 model assets and optional hosted API integration."""

    enabled: bool = True
    repo_path: str = "MiniMax-H3"
    api_base_url: str = ""
    api_key_env: str = "MINIMAX_API_KEY"
    sglang_base_url: str = ""
    default_short_edge: int = 768
    default_fps: int = 24
    default_audio_sample_rate: int = 32000
    trust_remote_code: bool = True


@dataclass
class AppConfig:
    app: AppSection = field(default_factory=AppSection)
    auth: AuthSection = field(default_factory=AuthSection)
    detection: DetectionSection = field(default_factory=DetectionSection)
    risk: RiskSection = field(default_factory=RiskSection)
    reporting: ReportingSection = field(default_factory=ReportingSection)
    security: SecuritySection = field(default_factory=SecuritySection)
    pii: PIISection = field(default_factory=PIISection)
    llm: LLMSection = field(default_factory=LLMSection)
    redis: RedisSection = field(default_factory=RedisSection)
    storage: StorageSection = field(default_factory=StorageSection)
    embedding: EmbeddingSection = field(default_factory=EmbeddingSection)
    rag: RAGSection = field(default_factory=RAGSection)
    notifications: NotificationsSection = field(default_factory=NotificationsSection)
    observability: ObservabilitySection = field(default_factory=ObservabilitySection)
    workers: WorkerSection = field(default_factory=WorkerSection)
    graph: GraphSection = field(default_factory=GraphSection)
    agentic: AgenticSection = field(default_factory=AgenticSection)
    minimax_h3: MiniMaxH3Section = field(default_factory=MiniMaxH3Section)
    base_dir: Path = field(default_factory=lambda: _REPO_ROOT)

    @property
    def database_url(self) -> str:
        return self.app.database_url

    @property
    def async_database_url(self) -> str:
        return self.app.async_database_url

    @property
    def is_production(self) -> bool:
        return self.app.env.lower() == "production"


# ----------------------------- validation ------------------------------

def validate_runtime_security(config: AppConfig | None = None) -> list[str]:
    cfg = config or get_config()
    issues: list[str] = []
    secret = os.getenv("AML_JWT_SECRET", cfg.security.jwt_secret)
    strict = _env_bool("AML_STRICT_SECURITY", cfg.security.strict_security or cfg.security.require_strong_jwt_secret)
    env = (os.getenv("AML_ENV") or cfg.app.env).lower()

    weak_secret = secret in {"", "change-me"} or len(secret) < 32
    if env == "production" and weak_secret:
        issues.append("AML_JWT_SECRET must be set to a strong random value (>=32 chars) in production.")
    elif weak_secret and strict:
        issues.append("AML_JWT_SECRET is using the default/weak value while strict security is enabled.")
    elif weak_secret:
        issues.append("AML_JWT_SECRET is using the default value")

    db_url = os.getenv("AML_DATABASE_URL") or cfg.app.database_url
    if env == "production" and str(db_url).startswith("sqlite"):
        issues.append("AML_DATABASE_URL should point to managed PostgreSQL in production.")

    if _env_bool("AML_LLM_ENABLED", cfg.llm.enabled) and not _env_bool("AML_LLM_REDACT_PII", cfg.llm.redact_pii):
        issues.append("LLM is enabled but AML_LLM_REDACT_PII is disabled.")
    # Graph (Track C)
    from aml_engine.graph.validation import validate_graph_config

    issues.extend(validate_graph_config(cfg))
    return issues


# ----------------------------- loader ----------------------------------

@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    configured_base = os.getenv("AML_CONFIG_DIR", str(_REPO_ROOT / "src" / "configs"))
    base = resolve_project_path(configured_base)
    if not base.exists():
        base = _REPO_ROOT / "src" / "configs"
    raw = _load_yaml(base / "settings.yaml")

    # Backward compat: allow redis.url or workers.redis_url
    workers_raw = raw.get("workers") if isinstance(raw.get("workers"), dict) else {}
    redis_raw = raw.get("redis") if isinstance(raw.get("redis"), dict) else {}
    if redis_raw.get("url") and not workers_raw.get("redis_url"):
        workers_raw = {**workers_raw, "redis_url": redis_raw.get("url")}

    cfg = AppConfig(
        app=_build(AppSection, raw.get("app")),
        auth=_build(AuthSection, raw.get("auth")),
        detection=_build(DetectionSection, raw.get("detection")),
        risk=_build(RiskSection, raw.get("risk")),
        reporting=_build(ReportingSection, raw.get("reporting")),
        security=_build(SecuritySection, raw.get("security")),
        pii=_build(PIISection, raw.get("pii")),
        llm=_build(LLMSection, raw.get("llm")),
        redis=_build(RedisSection, raw.get("redis")),
        storage=_build(StorageSection, raw.get("storage")),
        embedding=_build(EmbeddingSection, raw.get("embedding")),
        rag=_build(RAGSection, raw.get("rag")),
        notifications=_build(NotificationsSection, raw.get("notifications")),
        observability=_build(ObservabilitySection, raw.get("observability")),
        workers=_build(WorkerSection, workers_raw),
        graph=_build(GraphSection, raw.get("graph")),
        agentic=_build(AgenticSection, raw.get("agentic")),
        minimax_h3=_build(MiniMaxH3Section, raw.get("minimax_h3")),
        base_dir=_REPO_ROOT,
    )

    # App/env
    cfg.app.env = os.getenv("AML_ENV", cfg.app.env)
    cfg.app.database_url = os.getenv("AML_DATABASE_URL", cfg.app.database_url)
    cfg.app.async_database_url = os.getenv("AML_ASYNC_DATABASE_URL", cfg.app.async_database_url)
    cfg.app.default_org = os.getenv("AML_DEFAULT_ORG", cfg.app.default_org)
    cfg.app.jwt_ttl_seconds = _env_int("AML_JWT_TTL_SECONDS", _env_int("AML_APP_JWT_TTL_SECONDS", cfg.app.jwt_ttl_seconds))

    # Auth/security (keep both sections coherent)
    cfg.security.jwt_secret = os.getenv("AML_JWT_SECRET", cfg.security.jwt_secret)
    cfg.security.jwt_algorithm = os.getenv("AML_JWT_ALG", os.getenv("AML_JWT_ALGORITHM", cfg.security.jwt_algorithm))
    cfg.auth.jwt_alg = cfg.security.jwt_algorithm
    cfg.auth.jwt_ttl_seconds = cfg.app.jwt_ttl_seconds
    cfg.security.metrics_allowlist = _env_csv("AML_METRICS_ALLOWLIST", cfg.security.metrics_allowlist)
    cfg.security.metrics_public = _env_bool("AML_METRICS_PUBLIC", cfg.security.metrics_public)
    cfg.security.require_strong_jwt_secret = _env_bool("AML_REQUIRE_STRONG_JWT_SECRET", cfg.security.require_strong_jwt_secret)
    cfg.security.strict_security = _env_bool("AML_STRICT_SECURITY", cfg.security.strict_security)

    # PII
    cfg.pii.enabled = _env_bool("AML_PII_ENABLED", cfg.pii.enabled)
    cfg.pii.use_presidio = _env_bool("AML_PII_USE_PRESIDIO", cfg.pii.use_presidio)
    cfg.pii.placeholder_template = os.getenv("AML_PII_PLACEHOLDER_TEMPLATE", cfg.pii.placeholder_template)

    # LLM
    cfg.llm.enabled = _env_bool("AML_LLM_ENABLED", cfg.llm.enabled)
    cfg.llm.provider = os.getenv("AML_LLM_PROVIDER", cfg.llm.provider)
    cfg.llm.model = os.getenv("AML_LLM_MODEL", cfg.llm.model)
    cfg.llm.timeout_seconds = _env_float("AML_LLM_TIMEOUT_SECONDS", cfg.llm.timeout_seconds)
    cfg.llm.max_tokens = _env_int("AML_LLM_MAX_TOKENS", cfg.llm.max_tokens)
    cfg.llm.redact_pii = _env_bool("AML_LLM_REDACT_PII", cfg.llm.redact_pii)
    cfg.llm.block_on_pii = _env_bool("AML_LLM_BLOCK_ON_PII", cfg.llm.block_on_pii)
    cfg.llm.allow_provider_fallback = _env_bool("AML_LLM_ALLOW_FALLBACK", cfg.llm.allow_provider_fallback)
    cfg.llm.allowed_providers = _env_csv("AML_LLM_ALLOWED_PROVIDERS", cfg.llm.allowed_providers)
    cfg.llm.api_base = os.getenv("AML_LLM_API_BASE", os.getenv("PROJECT_AI_GATEWAY_BASE_URL", os.getenv("AI_GATEWAY_BASE_URL", cfg.llm.api_base)))
    cfg.llm.api_key_env = os.getenv("AML_LLM_API_KEY_ENV", cfg.llm.api_key_env)
    cfg.llm.gateway_user = os.getenv("AML_LLM_GATEWAY_USER", cfg.llm.gateway_user)
    cfg.llm.gateway_tags = _env_csv("AML_LLM_GATEWAY_TAGS", cfg.llm.gateway_tags)
    cfg.llm.system_prompt = os.getenv("AML_LLM_SYSTEM_PROMPT", cfg.llm.system_prompt)

    # Redis / workers
    redis_url = os.getenv("AML_REDIS_URL", cfg.workers.redis_url or cfg.redis.url)
    cfg.redis.url = redis_url
    cfg.workers.redis_url = redis_url

    # Storage
    cfg.storage.s3_enabled = _env_bool("AML_S3_ENABLED", cfg.storage.s3_enabled)
    cfg.storage.s3_bucket = os.getenv("AML_S3_BUCKET", cfg.storage.s3_bucket)
    cfg.storage.s3_region = os.getenv("AML_S3_REGION", cfg.storage.s3_region)
    endpoint_default = cfg.storage.endpoint_url or cfg.storage.s3_endpoint_url
    cfg.storage.endpoint_url = os.getenv("AML_S3_ENDPOINT_URL", endpoint_default)
    cfg.storage.s3_endpoint_url = cfg.storage.endpoint_url

    # Embeddings
    cfg.embedding.provider = os.getenv("AML_EMBEDDING_PROVIDER", cfg.embedding.provider)
    cfg.embedding.dim = _env_int("AML_EMBEDDING_DIM", cfg.embedding.dim)
    cfg.embedding.model = os.getenv("AML_EMBEDDING_MODEL", cfg.embedding.model)

    # RAG
    cfg.rag.enabled = _env_bool("AML_RAG_ENABLED", cfg.rag.enabled)
    cfg.rag.top_k = _env_int("AML_RAG_TOP_K", cfg.rag.top_k)
    cfg.rag.chunk_size = _env_int("AML_RAG_CHUNK_SIZE", cfg.rag.chunk_size)
    cfg.rag.chunk_overlap = _env_int("AML_RAG_CHUNK_OVERLAP", cfg.rag.chunk_overlap)
    cfg.rag.rerank_enabled = _env_bool("AML_RAG_RERANK_ENABLED", cfg.rag.rerank_enabled)
    cfg.rag.max_context_chars = _env_int("AML_RAG_MAX_CONTEXT_CHARS", cfg.rag.max_context_chars)
    cfg.rag.use_llm = _env_bool("AML_RAG_USE_LLM", cfg.rag.use_llm)

    # Notifications
    cfg.notifications.webhook_url = os.getenv("AML_WEBHOOK_URL", cfg.notifications.webhook_url)
    cfg.notifications.slack_webhook_url = os.getenv("AML_SLACK_WEBHOOK_URL", cfg.notifications.slack_webhook_url)
    cfg.notifications.teams_webhook_url = os.getenv("AML_TEAMS_WEBHOOK_URL", cfg.notifications.teams_webhook_url)

    # Graph (Layer 0)
    cfg.graph.enabled = _env_bool("AML_GRAPH_ENABLED", cfg.graph.enabled)
    cfg.graph.provider = os.getenv("AML_GRAPH_PROVIDER", cfg.graph.provider)
    cfg.graph.uri = os.getenv("AML_GRAPH_URI", cfg.graph.uri)
    cfg.graph.database = os.getenv("AML_GRAPH_DATABASE", cfg.graph.database)
    cfg.graph.username = os.getenv("AML_GRAPH_USERNAME", cfg.graph.username)
    cfg.graph.password = os.getenv("AML_GRAPH_PASSWORD", cfg.graph.password)
    cfg.graph.evidence_max_nodes = _env_int("AML_GRAPH_EVIDENCE_MAX_NODES", cfg.graph.evidence_max_nodes)
    cfg.graph.evidence_max_edges = _env_int("AML_GRAPH_EVIDENCE_MAX_EDGES", cfg.graph.evidence_max_edges)
    cfg.graph.evidence_max_hops = _env_int("AML_GRAPH_EVIDENCE_MAX_HOPS", cfg.graph.evidence_max_hops)

    # Agentic (Layer 1/2)
    cfg.agentic.primitives_enabled = _env_bool("AML_AGENTIC_PRIMITIVES_ENABLED", cfg.agentic.primitives_enabled)
    cfg.agentic.orchestration_enabled = _env_bool("AML_AGENTIC_ORCHESTRATION_ENABLED", cfg.agentic.orchestration_enabled)
    cfg.agentic.require_action_log = _env_bool("AML_AGENTIC_REQUIRE_ACTION_LOG", cfg.agentic.require_action_log)
    cfg.agentic.max_tool_steps_per_task = _env_int("AML_AGENTIC_MAX_TOOL_STEPS", cfg.agentic.max_tool_steps_per_task)

    # MiniMax-H3 (local model assets + optional hosted API)
    cfg.minimax_h3.enabled = _env_bool("AML_MINIMAX_H3_ENABLED", cfg.minimax_h3.enabled)
    cfg.minimax_h3.repo_path = os.getenv("AML_MINIMAX_H3_REPO_PATH", cfg.minimax_h3.repo_path)
    cfg.minimax_h3.api_base_url = os.getenv("AML_MINIMAX_H3_API_BASE_URL", os.getenv("MINIMAX_API_BASE_URL", cfg.minimax_h3.api_base_url))
    cfg.minimax_h3.api_key_env = os.getenv("AML_MINIMAX_H3_API_KEY_ENV", cfg.minimax_h3.api_key_env)
    cfg.minimax_h3.sglang_base_url = os.getenv("AML_MINIMAX_H3_SGLANG_BASE_URL", os.getenv("SGLANG_DEPLOYMENT_URL", cfg.minimax_h3.sglang_base_url))
    cfg.minimax_h3.default_short_edge = _env_int("AML_MINIMAX_H3_SHORT_EDGE", cfg.minimax_h3.default_short_edge)
    cfg.minimax_h3.default_fps = _env_int("AML_MINIMAX_H3_FPS", cfg.minimax_h3.default_fps)
    cfg.minimax_h3.default_audio_sample_rate = _env_int("AML_MINIMAX_H3_AUDIO_SR", cfg.minimax_h3.default_audio_sample_rate)
    cfg.minimax_h3.trust_remote_code = _env_bool("AML_MINIMAX_H3_TRUST_REMOTE_CODE", cfg.minimax_h3.trust_remote_code)

    # Observability
    default_log = "INFO" if cfg.is_production else "DEBUG"
    cfg.observability.log_level = os.getenv("AML_LOG_LEVEL", cfg.observability.log_level or default_log).upper()
    if not os.getenv("AML_LOG_LEVEL") and not (raw.get("observability") or {}).get("log_level"):
        cfg.observability.log_level = default_log

    # Serverless (Vercel) filesystem is read-only except /tmp.
    if os.getenv("VERCEL"):
        if str(cfg.app.database_url).startswith("sqlite"):
            cfg.app.database_url = os.getenv("AML_DATABASE_URL", "sqlite:////tmp/aml.db")
        if not os.path.isabs(cfg.reporting.output_dir):
            cfg.reporting.output_dir = "/tmp/reports"

    cfg.app.database_url = resolve_database_url(cfg.app.database_url, base_dir=cfg.base_dir)
    if cfg.app.async_database_url:
        cfg.app.async_database_url = resolve_database_url(cfg.app.async_database_url, base_dir=cfg.base_dir)
    cfg.reporting.output_dir = str(resolve_project_path(cfg.reporting.output_dir, base_dir=cfg.base_dir))
    cfg.minimax_h3.repo_path = str(resolve_project_path(cfg.minimax_h3.repo_path, base_dir=cfg.base_dir))
    return cfg


def reset_config() -> None:
    get_config.cache_clear()


def config_status() -> dict[str, Any]:
    """Safe config snapshot for diagnostics (no secrets)."""
    cfg = get_config()
    return {
        "app": {"name": cfg.app.name, "env": cfg.app.env, "default_org": cfg.app.default_org},
        "auth": {"jwt_alg": cfg.auth.jwt_alg, "jwt_ttl_seconds": cfg.auth.jwt_ttl_seconds},
        "database": {"configured": bool(cfg.database_url), "async_configured": bool(cfg.async_database_url)},
        "embedding": {"provider": cfg.embedding.provider, "dim": cfg.embedding.dim, "model": cfg.embedding.model},
        "rag": {"enabled": cfg.rag.enabled, "top_k": cfg.rag.top_k, "chunk_size": cfg.rag.chunk_size, "chunk_overlap": cfg.rag.chunk_overlap, "rerank_enabled": cfg.rag.rerank_enabled, "max_context_chars": cfg.rag.max_context_chars, "use_llm": cfg.rag.use_llm},
        "storage": {"s3_enabled": cfg.storage.s3_enabled, "s3_bucket": cfg.storage.s3_bucket, "s3_region": cfg.storage.s3_region},
        "workers": {"redis_configured": bool(cfg.workers.redis_url)},
        "pii": {"enabled": cfg.pii.enabled, "use_presidio": cfg.pii.use_presidio},
        "llm": {
            "enabled": cfg.llm.enabled,
            "provider": cfg.llm.provider,
            "model": cfg.llm.model,
            "redact_pii": cfg.llm.redact_pii,
            "block_on_pii": cfg.llm.block_on_pii,
            "allow_provider_fallback": cfg.llm.allow_provider_fallback,
            "allowed_providers": cfg.llm.allowed_providers,
            "api_base_configured": bool(cfg.llm.api_base),
            "api_key_env": cfg.llm.api_key_env,
        },
        "graph": {
            "enabled": cfg.graph.enabled,
            "provider": cfg.graph.provider,
            "evidence_max_hops": cfg.graph.evidence_max_hops,
        },
        "agentic": {
            "primitives_enabled": cfg.agentic.primitives_enabled,
            "orchestration_enabled": cfg.agentic.orchestration_enabled,
            "require_action_log": cfg.agentic.require_action_log,
            "max_tool_steps_per_task": cfg.agentic.max_tool_steps_per_task,
        },
        "minimax_h3": {
            "enabled": cfg.minimax_h3.enabled,
            "repo_path": cfg.minimax_h3.repo_path,
            "api_base_configured": bool(cfg.minimax_h3.api_base_url),
            "sglang_base_configured": bool(cfg.minimax_h3.sglang_base_url),
            "api_key_env": cfg.minimax_h3.api_key_env,
            "default_short_edge": cfg.minimax_h3.default_short_edge,
            "default_fps": cfg.minimax_h3.default_fps,
            "default_audio_sample_rate": cfg.minimax_h3.default_audio_sample_rate,
            "trust_remote_code": cfg.minimax_h3.trust_remote_code,
        },
        "security": {"metrics_public": cfg.security.metrics_public, "strict_security": cfg.security.strict_security},
        "observability": {"log_level": cfg.observability.log_level},
    }

