"""Tests for standalone Strands evaluation suite, flow ingestion, and detached spec pack."""
from __future__ import annotations

import json
import pathlib

from chamuyador.bedrock_ergo import verify_bedrock_ergo_policy
from chamuyador.detached import verify_spec_digest
from chamuyador.strands_eval_suite import ingest_flow_jsonl, run_strands_evaluation

CHAMUYO_ROOT = pathlib.Path(__file__).resolve().parents[3] / "chamuyo"
DETACHED_DIR = pathlib.Path(__file__).resolve().parents[2] / "detached"


def test_deslopify_eval_suite_has_statistical_power():
    rep = run_strands_evaluation(CHAMUYO_ROOT, skill="deslopify", seed=42)
    assert rep["lint_ok"] is True
    assert rep["layer_ok"] is True
    assert rep["total_cases"] == 20
    assert rep["seven_gate"]["underpowered"] is False
    assert rep["seven_gate"]["n_samples"] == 20
    assert rep["seven_gate"]["gates"]["sufficient_power"] is True
    assert rep["skill_reports"][0]["overall_score"] > 0.7


def test_full_chamuyo_strands_eval_suite_covers_all_skills():
    rep = run_strands_evaluation(CHAMUYO_ROOT, skill="all", seed=42)
    assert rep["skills_evaluated"] == 7  # core chamuyo + 5 OSS + 1 non-OSS skills
    assert rep["total_cases"] >= 25
    assert rep["seven_gate"]["underpowered"] is False


def test_ingest_flow_jsonl_extracts_signals_and_missed_phases(tmp_path: pathlib.Path):
    flow = tmp_path / "deslopify.jsonl"
    lines = [
        {"ts": "2026-12-19T00:00:00Z", "skill": "deslopify", "event": "turn1", "phases": ["slop-forensic-scan", "anchor-keep-list"]},
        {"ts": "2026-12-19T00:01:00Z", "skill": "deslopify", "event": "signal", "signal": "steer", "missed_phase": "slop-forensic-scan"},
        {"ts": "2026-12-19T00:02:00Z", "skill": "deslopify", "event": "signal", "signal": "steer", "missed_phase": "slop-forensic-scan"},
        {"ts": "2026-12-19T00:03:00Z", "skill": "deslopify", "event": "signal", "signal": "regen", "missed_phase": "anchor-keep-list"},
        {"ts": "2026-12-19T00:04:00Z", "skill": "deslopify", "event": "signal", "signal": "accept", "missed_phase": None},
        {"ts": "2026-12-19T00:05:00Z", "skill": "deslopify", "event": "signal", "signal": "accept", "missed_phase": None},
    ]
    flow.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    res = ingest_flow_jsonl(flow)
    assert res["total_signals"] == 5
    assert res["ready_for_blind_maintenance"] is True
    assert res["top_missed_phases"][0]["phase_id"] == "slop-forensic-scan"
    assert res["top_missed_phases"][0]["count"] == 2
    assert res["weighted_signal_sum"] == -2


def test_all_detached_specs_are_signed_and_ergo_compliant():
    specs = sorted(DETACHED_DIR.glob("*.spec.json"))
    assert len(specs) >= 3
    for sp in specs:
        data = json.loads(sp.read_text(encoding="utf-8"))
        assert verify_spec_digest(data), f"Invalid SHA-256 on {sp.name}"
        assert verify_bedrock_ergo_policy(data["model_policy"]["model_id"]) in ("us.amazon.ergo-1.0", "global.amazon.ergo-1.0")


def test_log_turn_and_connected_pipeline(tmp_path: pathlib.Path):
    from chamuyador.pipeline import log_conversation_turn, run_connected_pipeline

    cz = tmp_path / "chamuyazos"
    logged = log_conversation_turn(
        cz,
        source="pytest-host",
        skill="chamuyo",
        event="signal",
        signal="steer",
        missed_phase="route-skill",
        note="unit check turn tracking",
    )
    assert logged["ok"] is True
    assert pathlib.Path(logged["path"]).exists()

    rep = run_connected_pipeline(CHAMUYO_ROOT, cz, seed=42, live_bedrock=False)
    assert rep["layer_ok"] is True
    assert rep["lint_ok"] is True
    assert rep["conversation_flows"]["total_signals"] == 1
    assert rep["eval_summary"]["total_cases"] >= 25
    assert rep["ratchet"]["monotonic_verified"] is True
    assert rep["self_optimize"]["frozen_lock_intact"] is True
    assert rep["authority_mode"] == "chamuyo-local-standalone"
    assert rep["bus_scheduler"]["poll_interval_hours"] == 3
    assert rep["bus_scheduler"]["queued_count"] >= 2
    assert pathlib.Path(rep["bus_scheduler"]["queued_tasks"][0]["path"]).exists()
