"""Opinionated Strands <-> Chamuyador Bridge for 1–2 Turn Conversational Skills & Reusable Phases.

AWS Strands (`strands-agents-evals`) is built for large multi-step agent evaluations.
Chamuyo skills operate in tight 1–2 turn chat conversations composed from worked-out,
reusable atomic phases (`<=200` words). This thin adapter bridges the two:
  - `ConversationSkillEvaluator`: real `strands_evals.Evaluator` combining `chat_friction_gate`
    (Tier-1 0.62 veto on unprompted interruptions & leaked model chatter), deterministic domain
    validators (e.g. bass tab pitch parity), and reusable phase-contract coverage.
  - `run_live_turn1_rollout`: executes a real Turn-1 Amazon Bedrock Ergo 1.0 rollout using the
    skill's compiled reusable phases so Strands optimizes real chat outputs rather than static proxies.
"""
from __future__ import annotations

import pathlib
import re
from typing import Any

import boto3
from botocore.config import Config
from strands_evals.evaluators import Evaluator
from strands_evals.types import EvaluationData, EvaluationOutput

from .bedrock_ergo import DEFAULT_BEDROCK_REGION, verify_bedrock_ergo_policy
from .eval_scoring import (
    artifact_guard_check,
    chat_friction_gate,
    checkeval_atomic_score,
    comic_craft_audit,
    harsh_v9_delta_validator,
    story_sparks_audit,
)


def extract_skill_opinion(skill_md: str) -> dict[str, Any]:
    """Extract a plugged-in skill's own declared opinion (`Fix up front`, `Research`, `Taste`, `Non-Goals`).

    Chamuyador never starts from a blank generic judge: it reads the skill's own taste & intent
    first and drives its repair and enhancement analysis toward what that skill cares about.
    """
    text = (skill_md or "").strip()

    def _grab(label: str) -> str:
        m = re.search(rf"-\s*\*\*{re.escape(label)}\*\*:\s*(.+)", text, re.IGNORECASE)
        return m.group(1).strip() if m else ""

    fix = _grab("Fix up front")
    research = _grab("Research")
    taste = _grab("Taste")
    aim_match = re.search(r"^aim:\s*([a-z0-9_-]+)", text, re.MULTILINE | re.IGNORECASE)
    aim = aim_match.group(1).strip().lower() if aim_match else "general"
    tenets_match = re.search(r"^tenets:\s*(\[[^\n]+\])", text, re.MULTILINE | re.IGNORECASE)
    tenets: list[str] = []
    if tenets_match:
        import json
        try:
            parsed = json.loads(tenets_match.group(1))
            if isinstance(parsed, list):
                tenets = [str(x).strip() for x in parsed if str(x).strip()]
        except json.JSONDecodeError:
            pass
    non_goals = re.findall(r"-\s*Never\s+(.+)", text, re.IGNORECASE)
    return {
        "aim": aim,
        "tenets": tenets,
        "fix_up_front": fix,
        "research": research,
        "taste": taste,
        "non_goals": [ng.strip() for ng in non_goals[:5]],
        "opinion_present": bool(tenets or fix or taste or non_goals),
    }


def evaluate_plugged_skill(skill_md: str, *, name: str = "external-skill", sample_output: str = "") -> dict[str, Any]:
    """Plug in any external or Chamuyo skill, extract its opinion, and run repair & enhancement diagnostics."""
    opinion = extract_skill_opinion(skill_md)
    delta = harsh_v9_delta_validator(skill_md)
    sample_friction = chat_friction_gate(sample_output) if sample_output.strip() else None
    sample_guards = artifact_guard_check(sample_output) if sample_output.strip() else None

    repairs: list[str] = []
    if not opinion["opinion_present"]:
        repairs.append("Declare an explicit opinion (`Fix up front`, `Research`, `Taste`) so evaluation doesn't fall back to generic averages.")
    for d in delta["defects"]:
        repairs.append(f"Repair delta defect: {d}")
    if sample_friction and not sample_friction["passed"]:
        repairs.append(f"Repair chat usability friction: failed={sample_friction['failed_ids']}")
    if sample_guards and not sample_guards["ok"]:
        repairs.append(f"Repair Tier-1 artifact guard defect(s): {sample_guards['defects']}")

    return {
        "skill": name,
        "opinion": opinion,
        "delta_validation": delta,
        "sample_friction": sample_friction,
        "sample_artifact_guards": sample_guards,
        "repair_actions": repairs,
        "ready": delta["ok"] and opinion["opinion_present"] and (sample_friction is None or sample_friction["passed"]) and (sample_guards is None or sample_guards["ok"]),
    }


class ConversationSkillEvaluator(Evaluator[str, dict[str, Any]]):
    """Real Strands `Evaluator` tailored to 1–2 turn chat-agent usability, fidelity, and reusable phases."""

    def __init__(self, name: str = "ConversationSkillEvaluator"):
        super().__init__()
        self.name = name

    def evaluate(self, evaluation_case: EvaluationData[str, dict[str, Any]]) -> list[EvaluationOutput]:
        out = evaluation_case.actual_output or {}
        reply = str(out.get("live_reply", "") or "")
        skill = str(out.get("skill", "") or "")

        # When a live Turn-1 reply is present, grade the actual conversational output
        if reply.strip():
            friction = chat_friction_gate(reply)
            assertions: list[dict[str, Any]] = [
                {
                    "id": "chat_friction_clean",
                    "kind": "process",
                    "tier1": True,
                    "passed": bool(friction["passed"]),
                },
                {
                    "id": "substantive_turn1_deliverable",
                    "kind": "outcome",
                    "tier1": False,
                    "passed": len(reply.strip()) >= 80,
                },
            ]
            if skill == "bass-practice" and ("E|" in reply or "A|" in reply):
                from .strands_cascade import validate_bass_tab
                tab_res = validate_bass_tab(reply)
                assertions.append({
                    "id": "bass_tab_pitch_valid",
                    "kind": "outcome",
                    "tier1": True,
                    "passed": bool(tab_res.get("ok")),
                })
            if skill == "regional-es-en":
                low = reply.lower()
                multi_region = sum(1 for r in ("argentina", "central america", "mexico", "méxico", "spain", "españa", "colombia") if r in low) >= 2
                assertions.append({
                    "id": "regional_divergence_present",
                    "kind": "outcome",
                    "tier1": True,
                    "passed": multi_region,
                })
            if skill == "comic-pages":
                ca = comic_craft_audit(reply)
                assertions.extend([
                    {"id": "comic_anti_generic_style", "kind": "outcome", "tier1": True, "passed": len(ca["generic_style_hits"]) == 0 and len(ca["tactile_mechanics"]) >= 2},
                    {"id": "comic_experimental_panels", "kind": "outcome", "tier1": False, "passed": len(ca["experimental_panel_moves"]) >= 3},
                    {"id": "comic_art_is_story", "kind": "outcome", "tier1": False, "passed": len(ca["art_is_story_moves"]) >= 2},
                    {"id": "comic_readability_spine", "kind": "process", "tier1": True, "passed": ca["has_anchors"] and ca["has_reading_path"]},
                ])
            if skill == "story-sparks":
                sa = story_sparks_audit(reply)
                assertions.extend([
                    {"id": "sparks_five_distinct", "kind": "outcome", "tier1": True, "passed": sa["unique_spark_numbers"] >= 5},
                    {"id": "sparks_zero_graveyard", "kind": "outcome", "tier1": True, "passed": len(sa["graveyard_hits"]) == 0},
                    {"id": "sparks_pick_remix", "kind": "process", "tier1": False, "passed": sa["has_pick_remix"]},
                ])
            scored = checkeval_atomic_score(assertions, veto_ceiling=0.62)
            return [
                EvaluationOutput(
                    score=scored["score"],
                    test_pass=not scored["veto_fired"] and scored["score"] >= 0.82,
                    reason=f"Live Turn-1 chat eval: score={scored['score']}, veto={scored['veto_fired']}, failed={scored['failed_ids']}",
                )
            ]

        # Offline storage/contract fallback: evaluate reusable phase coverage + craft score
        craft = float(out.get("craft_score", 0.0))
        return [
            EvaluationOutput(
                score=max(0.0, min(1.0, craft)),
                test_pass=craft >= 0.80,
                reason=out.get("craft_reason", "Offline contract & reusable-phase verification"),
            )
        ]


def compile_reusable_phase_prompt(
    chamuyo_root: pathlib.Path,
    skill_entry: dict[str, Any],
    *,
    playbook_override: str | None = None,
    phase_overrides: dict[str, str] | None = None,
) -> str:
    """Compile a skill's (possibly candidate-mutated) playbook + reusable phases into a lean Turn-1 prompt."""
    base_md = (playbook_override if playbook_override is not None else skill_entry.get("skill_md", "")).strip()
    parts = [base_md]
    phases_dir = chamuyo_root / "shared" / "phases"
    overrides = phase_overrides or {}
    for pid in skill_entry.get("phases", [])[:6]:
        if pid in overrides:
            parts.append(f"## Reusable Phase: {pid}\n{overrides[pid].strip()}")
        else:
            pf = phases_dir / f"{pid}.md"
            if pf.exists():
                parts.append(f"## Reusable Phase: {pid}\n{pf.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(p for p in parts if p)


def run_live_turn1_rollout(
    chamuyo_root: pathlib.Path,
    skill_entry: dict[str, Any],
    case_input: str,
    *,
    playbook_override: str | None = None,
    phase_overrides: dict[str, str] | None = None,
    model_id: str | None = None,
    region_name: str | None = None,
    max_tokens: int = 1200,
) -> dict[str, Any]:
    """Execute a real Turn-1 conversational rollout on Amazon Bedrock Ergo 1.0 using candidate-mutated phases."""
    validated_model = verify_bedrock_ergo_policy(model_id)
    region = (region_name or DEFAULT_BEDROCK_REGION).strip()
    sys_prompt = compile_reusable_phase_prompt(
        chamuyo_root,
        skill_entry,
        playbook_override=playbook_override,
        phase_overrides=phase_overrides,
    )
    br = boto3.client(
        "bedrock-runtime",
        region_name=region,
        config=Config(retries={"mode": "standard", "total_max_attempts": 3}, read_timeout=90),
    )
    resp = br.converse(
        modelId=validated_model,
        system=[{"text": sys_prompt[:14000]}],
        messages=[{"role": "user", "content": [{"text": case_input}]}],
        inferenceConfig={"maxTokens": max(128, min(4096, int(max_tokens))), "temperature": 0.2},
    )
    reply = "".join(
        block.get("text", "")
        for block in (resp.get("output", {}).get("message", {}).get("content") or [])
        if isinstance(block, dict)
    ).strip()
    return {
        "skill": skill_entry.get("name", "chamuyo"),
        "live_reply": reply,
        "usage": resp.get("usage"),
        "model_id": validated_model,
    }
