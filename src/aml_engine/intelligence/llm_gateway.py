from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

from aml_engine.observability.agent_actions import log_agent_action
from aml_engine.security.pii import PIIScrubber


@dataclass
class LLMGatewayConfig:
    enabled: bool = False
    provider: str = "litellm"  # litellm | openai | project_ai_gateway | deterministic
    model: str = "gpt-4o-mini"
    timeout_seconds: float = 20.0
    max_tokens: int = 600
    redact_pii: bool = True
    block_on_pii: bool = False
    allow_provider_fallback: bool = False
    allowed_providers: list[str] = field(default_factory=lambda: ["deterministic", "litellm", "openai", "project_ai_gateway"])
    # Project AI Gateway (OpenAI-compatible) settings
    api_base: str = ""
    api_key_env: str = ""  # env var name containing API key/token (e.g. PROJECT_AI_GATEWAY_API_KEY)
    gateway_user: str = ""
    gateway_tags: list[str] = field(default_factory=list)


@dataclass
class LLMResult:
    ok: bool
    provider: str
    model: str
    content: str
    redacted: bool = False
    pii_findings: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    usage: dict[str, Any] = field(default_factory=dict)


class LLMGateway:
    """Unified LLM entrypoint with PII redaction and provider fallbacks.

    - Default is safe/offline-friendly: deterministic provider, no external call.
    - When enabled, supports LiteLLM, OpenAI SDK, and Project AI Gateway (OpenAI-compatible).
    - PII is redacted before provider calls unless explicitly disabled.
    """

    def __init__(self, config: LLMGatewayConfig | None = None):
        self.config = config or LLMGatewayConfig()
        self._pii = PIIScrubber(enabled=self.config.redact_pii, use_presidio=True)

    def complete(self, prompt: str, *, system: str | None = None, model: str | None = None) -> LLMResult:
        cfg = self.config
        model_name = model or cfg.model
        warnings: list[str] = []

        if not cfg.enabled:
            return LLMResult(
                ok=True,
                provider="disabled",
                model=model_name,
                content="LLM gateway disabled. No external model call was made.",
                warnings=["llm_disabled"],
            )

        scrub = self._pii.redact(prompt)
        safe_system = system or "You are an AML compliance assistant. Be factual, cite evidence, and never make legal determinations."
        if cfg.block_on_pii and scrub.findings:
            result = LLMResult(
                ok=False,
                provider="blocked",
                model=model_name,
                content="Request blocked because PII was detected.",
                redacted=True,
                pii_findings=scrub.findings,
                warnings=["pii_detected_blocked"],
            )
            self._audit(provider=(cfg.provider or "litellm").lower(), model=model_name, system=safe_system, prompt=scrub.redacted_text, result=result)
            return result

        safe_prompt = scrub.redacted_text

        provider = (cfg.provider or "litellm").lower()
        allowed = {p.lower() for p in (getattr(cfg, "allowed_providers", None) or [])}
        if allowed and provider not in allowed:
            result = LLMResult(
                ok=False,
                provider="blocked",
                model=model_name,
                content="LLM provider is not in allowlist.",
                redacted=bool(scrub.findings),
                pii_findings=scrub.findings,
                warnings=["provider_not_allowed"],
            )
            self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
            return result

        # Audit the redacted outbound payload metadata before provider egress.
        self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=None)

        result: LLMResult
        if provider == "deterministic":
            result = LLMResult(
                ok=True,
                provider="deterministic",
                model=model_name,
                content=self._deterministic_summary(safe_prompt),
                redacted=bool(scrub.findings),
                pii_findings=scrub.findings,
            )
            self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
            return result

        if provider in ("litellm", "auto"):
            try:
                result = self._complete_litellm(safe_system, safe_prompt, model_name, scrub.findings)
                self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
                return result
            except Exception as e:  # pragma: no cover - depends on optional deps/env
                warnings.append(f"litellm_failed:{type(e).__name__}")
                if not cfg.allow_provider_fallback:
                    result = LLMResult(False, "litellm", model_name, f"LiteLLM call failed: {e}", bool(scrub.findings), scrub.findings, warnings)
                    self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
                    return result

        if provider in ("project_ai_gateway", "ai_gateway", "vercel_ai_gateway", "vercel"):
            try:
                result = self._complete_project_ai_gateway(safe_system, safe_prompt, model_name, scrub.findings, warnings)
                self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
                return result
            except Exception as e:  # pragma: no cover
                warnings.append(f"project_ai_gateway_failed:{type(e).__name__}")
                result = LLMResult(False, "project_ai_gateway", model_name, f"Project AI Gateway call failed: {e}", bool(scrub.findings), scrub.findings, warnings)
                self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
                return result

        if provider in ("openai", "auto", "litellm"):
            try:
                result = self._complete_openai(safe_system, safe_prompt, model_name, scrub.findings, warnings)
                self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
                return result
            except Exception as e:  # pragma: no cover
                warnings.append(f"openai_failed:{type(e).__name__}")
                result = LLMResult(False, "openai", model_name, f"LLM call failed: {e}", bool(scrub.findings), scrub.findings, warnings)
                self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
                return result

        result = LLMResult(False, provider, model_name, f"Unsupported LLM provider: {provider}", bool(scrub.findings), scrub.findings, ["unsupported_provider"])
        self._audit(provider=provider, model=model_name, system=safe_system, prompt=safe_prompt, result=result)
        return result

    def _complete_litellm(self, system: str, prompt: str, model: str, pii_findings: list[dict[str, Any]]) -> LLMResult:
        from litellm import completion  # type: ignore

        resp = completion(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            timeout=self.config.timeout_seconds,
            max_tokens=self.config.max_tokens,
        )
        content = resp["choices"][0]["message"]["content"] or ""
        usage = dict(getattr(resp, "usage", {}) or {})
        return LLMResult(True, "litellm", model, content, bool(pii_findings), pii_findings, [], usage)

    def _resolve_api_key(self) -> str | None:
        # Explicit configured env var wins; then project gateway vars; then legacy fallbacks.
        names: list[str] = []
        if self.config.api_key_env:
            names.append(self.config.api_key_env)
        names.extend(["PROJECT_AI_GATEWAY_API_KEY", "AI_GATEWAY_API_KEY", "VERCEL_OIDC_TOKEN", "OPENAI_API_KEY"])
        for name in names:
            val = os.getenv(name)
            if val:
                return val
        return None

    def _complete_project_ai_gateway(self, system: str, prompt: str, model: str, pii_findings: list[dict[str, Any]], warnings: list[str]) -> LLMResult:
        """Call Project AI Gateway via OpenAI-compatible Chat Completions.

        Uses configured key env or PROJECT_AI_GATEWAY_API_KEY / AI_GATEWAY_API_KEY,
        and base URL from config / PROJECT_AI_GATEWAY_BASE_URL / AI_GATEWAY_BASE_URL.
        PII has already been redacted before this call.
        """
        from openai import OpenAI  # type: ignore

        base_url = (
            self.config.api_base
            or os.getenv("PROJECT_AI_GATEWAY_BASE_URL")
            or os.getenv("AI_GATEWAY_BASE_URL")
            or "https://ai-gateway.vercel.sh/v1"
        )
        api_key = self._resolve_api_key()
        if not api_key:
            raise RuntimeError("No AI gateway API key configured (set PROJECT_AI_GATEWAY_API_KEY or AML_LLM_API_KEY_ENV target)")

        client = OpenAI(api_key=api_key, base_url=base_url)
        extra_body: dict[str, Any] = {}
        gateway_opts: dict[str, Any] = {}
        if self.config.gateway_user:
            gateway_opts["user"] = self.config.gateway_user
        if self.config.gateway_tags:
            gateway_opts["tags"] = list(self.config.gateway_tags)
        if gateway_opts:
            extra_body["providerOptions"] = {"gateway": gateway_opts}

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "timeout": self.config.timeout_seconds,
            "max_tokens": self.config.max_tokens,
        }
        if extra_body:
            kwargs["extra_body"] = extra_body

        resp = client.chat.completions.create(**kwargs)
        content = (resp.choices[0].message.content or "") if resp.choices else ""
        usage = {}
        if getattr(resp, "usage", None):
            usage = resp.usage.model_dump() if hasattr(resp.usage, "model_dump") else dict(resp.usage)
        return LLMResult(True, "project_ai_gateway", model, content, bool(pii_findings), pii_findings, warnings, usage)

    def _complete_openai(self, system: str, prompt: str, model: str, pii_findings: list[dict[str, Any]], warnings: list[str]) -> LLMResult:
        from openai import OpenAI  # type: ignore

        client = OpenAI()
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            timeout=self.config.timeout_seconds,
            max_tokens=self.config.max_tokens,
        )
        content = (resp.choices[0].message.content or "") if resp.choices else ""
        usage = {}
        if getattr(resp, "usage", None):
            usage = resp.usage.model_dump() if hasattr(resp.usage, "model_dump") else dict(resp.usage)
        return LLMResult(True, "openai", model, content, bool(pii_findings), pii_findings, warnings, usage)

    def _audit(self, *, provider: str, model: str, system: str, prompt: str, result: LLMResult | None) -> None:
        """Persist redacted egress metadata for audit (never raw PII)."""
        try:
            log_agent_action(
                agent_role="llm_gateway",
                tool_name="llm.complete",
                status="blocked" if (result and not result.ok) else ("ok" if result else "requested"),
                input_summary={
                    "provider": provider,
                    "model": model,
                    "redaction_applied": self.config.redact_pii,
                    "system_preview": (system or "")[:300],
                    "prompt_preview": (prompt or "")[:500],
                    "prompt_chars": len(prompt or ""),
                },
                output_summary={
                    "ok": None if result is None else result.ok,
                    "warnings": [] if result is None else result.warnings,
                    "pii_findings_count": 0 if result is None else len(result.pii_findings),
                },
                evidence_refs={"refs": []},
                actor="llm_gateway",
                strict=False,
            )
        except Exception:
            pass

    def _deterministic_summary(self, prompt: str) -> str:
        # No external model: return a bounded, auditable placeholder.
        lines = [ln.strip() for ln in prompt.splitlines() if ln.strip()]
        head = lines[:6]
        return "Deterministic local fallback (no external model call). Key input lines:\n- " + "\n- ".join(head[:6])
