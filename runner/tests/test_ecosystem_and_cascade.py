"""Tests for All-Skills Ecosystem Review, real AWS Strands Cascade, and E-A-D-G bass tab validator."""
from __future__ import annotations

import pathlib

from strands_evals import Case, Experiment

from chamuyador.ecosystem_review import run_ecosystem_review
from chamuyador.strands_cascade import (
    build_contract_cascade,
    build_live_ergo_evaluators,
    validate_bass_tab,
)

CHAMUYO_ROOT = pathlib.Path(__file__).resolve().parents[3] / "chamuyo"


def test_real_strands_cascade_fast_and_fallback_escalation():
    cascade = build_contract_cascade()
    exp = Experiment(
        cases=[
            Case(name="high", input="clean"),
            Case(name="borderline", input="near threshold"),
        ],
        evaluators=[cascade],
    )

    def task(case: Case):
        score = 0.95 if case.name == "high" else 0.78
        return {"output": {"dead_knobs": 0, "tier1_count": 0, "craft_score": score, "craft_reason": "ok"}}

    rep = exp.run_evaluations(task)
    hi_rows, border_rows = rep.detailed_results[0], rep.detailed_results[1]
    assert all((r.metadata or {}).get("path") == "fast" for r in hi_rows)
    assert any((r.metadata or {}).get("path") == "fallback" for r in border_rows)


def test_bass_tab_validator_catches_wrong_fret_and_passes_accurate_tab():
    good = """
G|-------------------------------|
D|-------------0-2-x---0---------|
A|-------0h2-------------2-0-----|
E|-0-x-3---------------------3---|
"""
    ok = validate_bass_tab(good, ["E1", "G1", "A1", "B1", "D2", "E2", "D2", "B1", "A1", "G1"])
    assert ok["ok"] is True, ok
    bad = validate_bass_tab(good, ["E1", "F#1", "A1", "B1", "D2", "E2", "D2", "B1", "A1", "G1"])
    assert bad["ok"] is False and len(bad["mismatches"]) >= 1


def test_live_ergo_evaluator_factory_binds_ergo_without_network():
    evs = build_live_ergo_evaluators()
    assert set(evs.keys()) == {"skill_selection", "skill_following", "anti_stereotype", "multimodal_quality"}


def test_ecosystem_review_zero_orphans_and_high_health():
    rep = run_ecosystem_review(CHAMUYO_ROOT)
    assert rep["summary"]["installable_skill_md_count"] == 1
    assert rep["summary"]["subskills_count"] == 6
    assert rep["summary"]["phases_count"] >= 18
    assert rep["summary"]["layer_ok"] is True
    assert rep["summary"]["lint_clean"] is True
    assert rep["bass_tab_check"]["ok"] is True
    assert rep["strands_cascade"]["passed_count"] == rep["strands_cascade"]["skills_checked"]
    assert rep["health_score"] >= 85.0
