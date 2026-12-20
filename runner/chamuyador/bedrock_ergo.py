"""Strict Amazon Bedrock + Amazon Ergo 1.0 Model Policy for Chamuyador.

Every live AI call inside Chamuyador (internal agents, Strands Optimizer Reflection,
live judges, and detached workers) MUST execute via Amazon Bedrock using an active
Amazon Ergo 1.0 cross-region inference profile:
  - `us.amazon.ergo-1.0` (default)
  - `global.amazon.ergo-1.0`

Bare `amazon.ergo-1.0` is rejected explicitly because Amazon Bedrock requires
cross-region inference profiles for Ergo 1.0 (direct bare ID returns HTTP 400).
"""
from __future__ import annotations

import os
import time
from typing import Any

from botocore.config import Config
from strands import Agent
from strands.models import BedrockModel

PROVIDER = "amazon-bedrock"
DEFAULT_BEDROCK_REGION = os.environ.get("CHAMUYADOR_BEDROCK_REGION") or os.environ.get("AWS_REGION") or "us-east-1"
DEFAULT_ERGO_MODEL_ID = "us.amazon.ergo-1.0"
ALLOWED_ERGO_PROFILES = ("us.amazon.ergo-1.0", "global.amazon.ergo-1.0")
ERGO_SPEC = {
    "provider": PROVIDER,
    "family": "Amazon Ergo 1.0",
    "architecture": "1.1T MoE (55B active)",
    "context_window": 1_000_000,
    "max_output_tokens": 131_072,
    "default_model_id": DEFAULT_ERGO_MODEL_ID,
    "allowed_profiles": list(ALLOWED_ERGO_PROFILES),
    "default_region": DEFAULT_BEDROCK_REGION,
    "iam_actions": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
}


def verify_bedrock_ergo_policy(model_id: str | None = None) -> str:
    """Validate that `model_id` is an approved Amazon Ergo 1.0 Bedrock inference profile."""
    chosen = (model_id or os.environ.get("CHAMUYADOR_ERGO_MODEL_ID") or DEFAULT_ERGO_MODEL_ID).strip()
    if chosen == "amazon.ergo-1.0":
        raise ValueError(
            "Bare 'amazon.ergo-1.0' is not supported directly on Amazon Bedrock (returns HTTP 400). "
            "Use cross-region inference profile 'us.amazon.ergo-1.0' or 'global.amazon.ergo-1.0'."
        )
    if chosen not in ALLOWED_ERGO_PROFILES:
        raise ValueError(
            f"Model '{chosen}' violates Chamuyador AI policy. "
            f"Only Amazon Bedrock Ergo profiles {ALLOWED_ERGO_PROFILES} are allowed."
        )
    return chosen


def get_model_policy(model_id: str | None = None, region_name: str | None = None) -> dict[str, Any]:
    validated = verify_bedrock_ergo_policy(model_id)
    region = (region_name or DEFAULT_BEDROCK_REGION).strip()
    return {
        **ERGO_SPEC,
        "model_id": validated,
        "region": region,
    }


def create_ergo_bedrock_model(
    *,
    model_id: str | None = None,
    region_name: str | None = None,
    max_tokens: int = 8192,
    temperature: float | None = None,
) -> BedrockModel:
    """Instantiate a real Strands `BedrockModel` pinned strictly to Amazon Ergo 1.0."""
    validated_id = verify_bedrock_ergo_policy(model_id)
    region = (region_name or DEFAULT_BEDROCK_REGION).strip()
    boto_cfg = Config(retries={"mode": "standard", "total_max_attempts": 10}, read_timeout=120)
    kwargs: dict[str, Any] = {
        "model_id": validated_id,
        "region_name": region,
        "max_tokens": max_tokens,
        "boto_client_config": boto_cfg,
    }
    if temperature is not None:
        kwargs["temperature"] = temperature
    return BedrockModel(**kwargs)


def create_single_ergo_agent(
    *,
    name: str = "chamuyador-ergo",
    system_prompt: str = (
        "You are Chamuyador's single Amazon Bedrock Ergo 1.0 agent. "
        "Keep outputs concise, accurate, and grounded in observed baselines and run evidence."
    ),
    tools: list[Any] | None = None,
    model_id: str | None = None,
    region_name: str | None = None,
    max_tokens: int = 2048,
    temperature: float | None = None,
) -> Agent:
    """Create a single lightweight Strands Agent backed by Amazon Bedrock Ergo 1.0 (no multi-agent fleet)."""
    model = create_ergo_bedrock_model(
        model_id=model_id,
        region_name=region_name,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return Agent(
        name=name,
        model=model,
        system_prompt=system_prompt,
        tools=tools or [],
    )


def run_ergo_smoke_check(
    *,
    model_id: str | None = None,
    region_name: str | None = None,
    prompt: str = "Reply with exactly: ERGO_OK",
) -> dict[str, Any]:
    """Run a tiny single-agent live health check against Amazon Bedrock Ergo 1.0."""
    validated_id = verify_bedrock_ergo_policy(model_id)
    region = (region_name or DEFAULT_BEDROCK_REGION).strip()
    t0 = time.perf_counter()
    try:
        agent = create_single_ergo_agent(
            model_id=validated_id,
            region_name=region,
            max_tokens=64,
            temperature=0.0,
        )
        res = agent(prompt)
        text = str(res).strip()
        return {
            "ok": True,
            "mode": "single-agent-bedrock-ergo",
            "model_id": validated_id,
            "region": region,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
            "response_preview": text[:200],
            "error": None,
            "remediation": None,
        }
    except Exception as exc:
        msg = str(exc)
        remediation = (
            "Run 'aws login' (or refresh AWS credentials) and re-run: "
            "cd chamuyador/runner && .venv/bin/python -m chamuyador.cli ergo-smoke"
            if any(tok in msg.lower() for tok in ("expired", "token", "credential", "login", "sso", "unauthorized"))
            else f"Verify Bedrock model access for '{validated_id}' in region '{region}'."
        )
        return {
            "ok": False,
            "mode": "single-agent-bedrock-ergo",
            "model_id": validated_id,
            "region": region,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
            "response_preview": "",
            "error": msg[:400],
            "remediation": remediation,
        }
