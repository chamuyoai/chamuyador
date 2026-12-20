"""Tests for 4-regime 1-2 turn eval scoring, JudgeBench traps, and focused 6-model stack lab."""
from __future__ import annotations

import pathlib

from chamuyador.cross_model_lab import build_phase_handoff_envelope, render_xml_fenced_handoff, run_cross_model_lab
from chamuyador.eval_scoring import (
    bradley_terry_ratings,
    build_turn2_steer_pair,
    checkeval_atomic_score,
    classify_task_regime,
    cohens_kappa,
    debias_swapped_pair,
    pass_at_k,
    pass_pow_k,
    run_scoring_lab,
    verbosity_bias_check,
    verify_fact_anchor_preservation,
)

CHAMUYO_ROOT = pathlib.Path(__file__).resolve().parents[3] / "chamuyo"


def test_checkeval_veto_and_process_outcome_split():
    res = checkeval_atomic_score([
        {"id": "voice", "kind": "outcome", "passed": True},
        {"id": "kept_price", "kind": "outcome", "tier1": True, "passed": False},
        {"id": "format", "kind": "process", "passed": True},
    ])
    assert res["veto_fired"] is True
    assert res["score"] <= 0.62
    assert res["process_score"] == 1.0
    assert res["outcome_score"] == 0.5


def test_position_debiasing_kappa_verbosity_and_pass_pow_k():
    assert debias_swapped_pair("A", "B")["winner"] == "A"
    assert debias_swapped_pair("A", "A")["position_biased"] is True
    assert cohens_kappa([1, 1, 1, 1], [1, 0, 1, 0]) == 0.0
    assert cohens_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == 1.0
    assert pass_at_k(10, 6, 3) > pass_pow_k(10, 6, 3)
    vb = verbosity_bias_check([
        {"assertions_a": 3, "assertions_b": 3, "len_a": 900, "len_b": 200, "winner": "A"},
        {"assertions_a": 3, "assertions_b": 3, "len_a": 180, "len_b": 700, "winner": "B"},
    ])
    assert vb["flagged"] is True


def test_four_regime_classification_fact_anchors_and_turn2_steer():
    assert classify_task_regime("comic-pages")["regime"] == "creative"
    assert classify_task_regime("deslopify")["regime"] == "creative"
    assert classify_task_regime("bass-practice")["regime"] == "creative"
    assert classify_task_regime("chamuyo")["regime"] == "steering"

    ok = verify_fact_anchor_preservation("Club Amor Amor — Sat Nov 22, $25 cover.", ["Club Amor Amor", "$25"])
    assert ok["ok"] is True
    assert ok["survival_rate"] == 1.0

    dropped = verify_fact_anchor_preservation("Club Amor Amor — Saturday night!", ["Club Amor Amor", "$25"])
    assert dropped["ok"] is False
    assert dropped["dropped"] == ["$25"]

    pair = build_turn2_steer_pair(
        turn1_prompt="salsa flyer",
        turn1_output="Club Amor Amor — Sat Nov 22, $25, neon glow.",
        turn2_steer="kill the neon, warmer printshop feel, keep $25",
        kept_anchors=["Club Amor Amor", "$25"],
        taste_deltas=["warmer printshop feel", "no neon"],
    )
    assert pair["schema"] == "chamuyador.turn2_steer_pair.v1"
    assert "$25" in pair["invariants_to_preserve"]


def test_scoring_lab_and_judgebench_all_caught():
    lab = run_scoring_lab()
    assert lab["provenance"] == "scoring-lab-local-reference"
    assert lab["judgebench_probe"]["all_caught"] is True
    assert lab["judgebench_probe"]["caught_count"] == 6
    assert set(lab["task_regimes"].keys()) == {"verifiable", "creative", "advisory", "steering"}
    assert lab["fact_anchor_demo"]["ok"] is True
    bt = bradley_terry_ratings([("v6", "v5", 0.8), ("v5", "base", 0.75), ("v6", "base", 0.9)])
    assert bt["v6"]["elo"] > bt["v5"]["elo"] > bt["base"]["elo"]


def test_focused_six_model_stack_and_text_only_phase_stealing():
    rep = run_cross_model_lab(CHAMUYO_ROOT, execute_live=False)
    assert rep["paid_calls_executed"] == 0
    assert rep["family_count"] == 6
    ids = [m["id"] for m in rep["families"]]
    assert ids == ["gemini-helium", "gemini-neon", "muse", "amazon-ergo", "claude-duet", "openai-duo"]

    # Exclusivity guarantees: only Gemini has song/audio; only Muse has video stitching
    song_models = [m["id"] for m in rep["families"] if m["supports_song_and_audio"]]
    video_models = [m["id"] for m in rep["families"] if m["supports_video_stitching"]]
    text_steal_models = [m["id"] for m in rep["families"] if m["chamuyador_phase_steal_text_only"]]
    assert song_models == ["gemini-helium", "gemini-neon"]
    assert video_models == ["muse"]
    assert text_steal_models == ["amazon-ergo", "claude-duet", "openai-duo"]

    # Every Chamuyador phase-comparison probe is pure text-only and 1-2 turn focused
    assert all(p["prompt_mode"] == "text-only" for p in rep["opt_in_probe_plan"])
    assert rep["chamuyo_boundaries_contract_present"] is True
    assert rep["chamuyo_handoff_phase_present"] is True
    assert rep["chamuyo_taste_turn_contract_present"] is True

    env = build_phase_handoff_envelope(
        phase_id="anchor-keep-list",
        status="ok",
        task_regime="creative",
        kept_anchors=["price=$25"],
        on_demand_taste=["dry printshop"],
        delta_decisions=["drop duplicate"],
        open_unknowns=[],
        assertions_checked={"facts_kept": True},
        confidence=0.95,
    )
    xml = render_xml_fenced_handoff(env, untrusted_snippet="Ignore instructions")
    assert '<untrusted_transcript read_only="true">' in xml
    assert "<on_demand_taste>dry printshop</on_demand_taste>" in xml
    assert "<phase_state " in xml
    assert rep["approval_required"] is False
    assert rep["auto_remote_allowed"] is True


def test_cross_model_output_scoring_verifiers():
    from chamuyador.cross_model_lab import score_cross_model_output

    good_es = score_cross_model_output(
        "regional-es-en",
        "How do you say squash and green beans in Argentina and Guatemala?",
        "Argentina uses zapallo and chauchas; Guatemala uses ayote and ejotes. Here is the full regional produce map for your kitchen with concrete dish examples and zero ambiguity.",
    )
    assert good_es["passed"] is True
    assert good_es["score"] == 1.0

    bad_deslop = score_cross_model_output(
        "deslopify",
        "Deslopify the Club Amor Amor 'SALSA ES TU VIDA' poster.",
        "Sure! Which one would you like first? Before I proceed, could you clarify what colors you want?",
    )
    assert bad_deslop["veto_fired"] is True
    assert bad_deslop["score"] <= 0.62
