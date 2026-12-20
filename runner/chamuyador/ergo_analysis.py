"""Centralized Amazon Bedrock Ergo 1.0 Analysis & Summarization Engine.

All Chamuyador analytical narratives, executive summaries, friction syntheses, and
proposal critiques route through this module strictly using Amazon Bedrock + Amazon Ergo 1.0
(`us.amazon.ergo-1.0` or `global.amazon.ergo-1.0`). Zero fallback to non-Ergo models.

Statuses returned honestly:
  - `executed`              — live Bedrock Ergo 1.0 invocation succeeded
  - `blocked_aws_allowlist` — live call attempted and rejected by AWS Bedrock (verbatim error attached)
  - `offline_no_ai`         — deterministic summary built without spending Bedrock tokens
"""
from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from .bedrock_ergo import DEFAULT_BEDROCK_REGION, get_model_policy, verify_bedrock_ergo_policy

DEFAULT_CHAMUYAZOS = pathlib.Path(__file__).resolve().parents[3] / "chamuyazos"


def build_analysis_packet(chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS) -> dict[str, Any]:
    """Assemble a compact, read-only analytical packet from expendable `chamuyazos/`."""
    report_path = chamuyazos_root / "data" / "runs" / "connected-pipeline" / "latest-report.json"
    evicted_path = chamuyazos_root / "data" / "memory" / "evicted.jsonl"
    prop_dir = chamuyazos_root / "bus" / "outbox" / "proposals"

    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    evicted = []
    if evicted_path.exists():
        evicted = [json.loads(ln) for ln in evicted_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    proposals = []
    if prop_dir.exists():
        for p in sorted(prop_dir.glob("*.json")):
            proposals.append({"file": p.name, "preview": p.read_text(encoding="utf-8")[:400]})

    eval_sum = report.get("eval_summary") or {}
    flows = report.get("conversation_flows") or {}
    sched = report.get("bus_scheduler") or {}
    scores = eval_sum.get("scores") or []
    return {
        "schema": "chamuyador.ergo_analysis_packet.v1",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "authority_mode": report.get("authority_mode", "unknown"),
        "skills_count": report.get("skills_count", 0),
        "phases_count": report.get("phases_count", 0),
        "signals_total": flows.get("total_signals", 0),
        "accept_rate": flows.get("accept_rate", 0.0),
        "top_missed_phases": flows.get("top_missed_phases", []),
        "evicted_memory_count": len(evicted),
        "proposals_count": len(proposals),
        "proposals": proposals,
        "weakest_skills": scores[:3],
        "strongest_skills": scores[-3:],
        "queued_tasks": sched.get("queued_tasks", []),
        "ratchet": report.get("ratchet"),
        "self_optimize": report.get("self_optimize"),
    }


def _deterministic_summary(packet: dict[str, Any]) -> str:
    weak = ", ".join(f"{x['skill']} ({x['overall']:.4f})" for x in packet.get("weakest_skills", [])) or "none"
    hotspots = ", ".join(f"{h['phase_id']} ({h['count']})" for h in packet.get("top_missed_phases", [])[:3]) or "none"
    return (
        f"Mode: {packet['authority_mode']} | Pack: {packet['skills_count']} skills / {packet['phases_count']} phases | "
        f"Signals: {packet['signals_total']} (accept_rate={packet['accept_rate']:.2f}) | "
        f"Weakest: {weak} | Hotspots: {hotspots} | "
        f"Evicted memory: {packet['evicted_memory_count']} | Proposals: {packet['proposals_count']} | "
        f"Queued bus tasks: {len(packet.get('queued_tasks', []))}."
    )


def run_ergo_analysis(
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    *,
    live_bedrock: bool = True,
    model_id: str | None = None,
    region_name: str | None = None,
    max_tokens: int = 1024,
) -> dict[str, Any]:
    """Produce an analysis & executive summary strictly via Amazon Bedrock Ergo 1.0 (or honest offline mode)."""
    validated_model = verify_bedrock_ergo_policy(model_id)
    region = (region_name or DEFAULT_BEDROCK_REGION).strip()
    policy = get_model_policy(model_id=validated_model, region_name=region)
    packet = build_analysis_packet(chamuyazos_root)

    prompt = (
        "You are Chamuyador's Amazon Ergo 1.0 analysis engine. Summarize this system snapshot concisely "
        "in 4 sections: (1) Health & Eval Signals, (2) Top Friction Hotspots, (3) Recommended Bus Tasks, "
        "(4) Single-Writer / Proposal Risks. Never invent metrics not present in the JSON.\n\n"
        + json.dumps(packet, indent=2)
    )

    result: dict[str, Any] = {
        "schema": "chamuyador.ergo_analysis.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_policy": policy,
        "status": "offline_no_ai",
        "summary": _deterministic_summary(packet),
        "usage": None,
        "error": None,
        "packet": packet,
    }

    if live_bedrock:
        try:
            br = boto3.client(
                "bedrock-runtime",
                region_name=region,
                config=Config(retries={"mode": "standard", "total_max_attempts": 3}, read_timeout=90),
            )
            resp = br.converse(
                modelId=validated_model,
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": max(64, min(4096, int(max_tokens)))},
            )
            text = resp["output"]["message"]["content"][0]["text"]
            result["status"] = "executed"
            result["summary"] = text
            result["usage"] = resp.get("usage")
        except (ClientError, BotoCoreError) as exc:
            result["status"] = "blocked_aws_allowlist" if "AccessDeniedException" in str(exc) else "bedrock_error"
            result["error"] = str(exc)

    radar_dir = chamuyazos_root / "bus" / "outbox" / "radar"
    radar_dir.mkdir(parents=True, exist_ok=True)
    (radar_dir / "latest-ergo-analysis.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result
