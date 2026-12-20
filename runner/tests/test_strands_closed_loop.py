"""Tests for full Strands integration: Alternate + LearningsProposer, GraphBuilder DAG, and closed-loop evolution."""
from __future__ import annotations

import pathlib
import shutil

from chamuyador.eval_scoring import artifact_guard_check, chat_friction_gate, story_sparks_audit
from chamuyador.evolution_loop import evolve_subskill
from chamuyador.internal_agents import run_internal_inspection_and_self_optimize
from chamuyador.prompt_hierarchy import formulate_idea, record_live_t1_probe_result, run_prompt_hierarchy_cycle
from chamuyador.strands_engine import run_strands_optimizer

CHAMUYO_ROOT = pathlib.Path(__file__).resolve().parents[3] / "chamuyo"


def test_strands_optimizer_populates_real_scores_diffs_and_alternate_schedule():
    res = run_strands_optimizer(
        CHAMUYO_ROOT,
        "deslopify",
        search_strategy="tpe",
        objective_mode="weighted",
        max_rollouts=48,
        max_iterations=3,
        seed=42,
        live_bedrock=False,
        include_text=True,
    )
    assert res["sdk"]["schedule"] == "Alternate"
    assert "learnings_proposer" in res["sdk"]["blocks"]
    # Real scores MUST be populated from OptimizationResult.validation/test/rows (never empty {})
    assert "OutputEvaluator" in res["baseline_scores"]
    assert "OutputEvaluator" in res["best_scores"]
    assert res["test_comparison"] is not None
    assert res["test_comparison"]["objective"]["n_cases"] >= 1


def test_internal_fleet_executes_real_strands_graphbuilder_dag_and_session():
    res = run_internal_inspection_and_self_optimize(
        CHAMUYO_ROOT,
        max_rollouts=48,
        max_iterations=2,
        seed=7,
        live_bedrock=False,
    )
    assert res["sdk"]["graph_class"] == "strands.multiagent.GraphBuilder"
    assert res["sdk"]["session_class"] == "strands.session.SnapshotSessionManager"
    g = res["strands_graph"]
    assert g["executed"] is True
    assert g["completed_nodes"] == 7
    assert g["execution_order"] == [
        "inspector",
        "cartographer",
        "challenger",
        "judge",
        "diagnostician",
        "optimizer",
        "steward",
    ]


def test_closed_loop_evolution_applies_learnings_and_rolls_back_on_defect(tmp_path: pathlib.Path):
    # Copy chamuyo/ into an isolated sandbox and strip typed contracts from one phase to prove closed-loop repair
    sandbox_chamuyo = tmp_path / "chamuyo"
    sandbox_cz = tmp_path / "chamuyazos"
    shutil.copytree(CHAMUYO_ROOT, sandbox_chamuyo)

    dialect_phase = sandbox_chamuyo / "shared" / "phases" / "dialect-map.md"
    raw = dialect_phase.read_text(encoding="utf-8")
    stripped = "\n".join(
        ln for ln in raw.splitlines() if not ln.startswith(("requires:", "emits:", "shelf_life:"))
    ) + "\n"
    dialect_phase.write_text(stripped, encoding="utf-8")

    # 1. Closed-loop apply should repair the untyped phase, re-check all gates, and verify real score lift
    applied = evolve_subskill(
        sandbox_chamuyo,
        "regional-es-en",
        chamuyazos_root=sandbox_cz,
        apply=True,
        live_bedrock=False,
        seed=42,
    )
    assert applied["decision"] == "APPLIED_AND_VERIFIED"
    assert applied["deltas"]["typed_phases"] >= 1
    assert applied["deltas"]["strands_overall_score"] > 0.0
    assert applied["after"]["local_check_ok"] is True
    assert applied["after"]["layer_ok"] is True
    assert applied["agent_skills_verified"] is True

    # 2. Injected Layer-Firewall defect MUST automatically roll back cleanly and log to negative memory
    rolled = evolve_subskill(
        sandbox_chamuyo,
        "regional-es-en",
        chamuyazos_root=sandbox_cz,
        apply=True,
        live_bedrock=False,
        seed=42,
        force_inject_defect_for_rollback_test=True,
    )
    assert rolled["decision"] == "ROLLED_BACK"
    assert "LAYER_FIREWALL_VIOLATION" in (rolled["rollback_reason"] or "")
    assert rolled["after"]["layer_ok"] is True
    assert (sandbox_cz / "data" / "memory" / "negative-evolution.jsonl").exists()


def test_tightened_subtle_friction_and_prose_slop_guards():
    subtle_interrupt = chat_friction_gate(
        "Before we dive in, could you tell me which country dialect of Spanish you prefer?"
    )
    assert subtle_interrupt["passed"] is False
    assert subtle_interrupt["unprompted_interruption"] is True
    assert subtle_interrupt["veto_fired"] is True

    subtle_slop = artifact_guard_check(
        "Not just a concert, it is a transcendent evening that invites you to delve into a tapestry of rhythm."
    )
    assert subtle_slop["ok"] is False
    assert subtle_slop["prose_slop"] is True
    assert "PROSE_SLOP_CLICHE_DEFECT" in subtle_slop["defects"]


def test_prompt_testing_hierarchy_formulate_probe_and_firewall(tmp_path: pathlib.Path):
    import pytest

    cz = tmp_path / "chamuyazos"
    # Layer Firewall must reject harness tokens inside standalone portable ideas
    with pytest.raises(ValueError, match="LAYER_FIREWALL_BLOCK"):
        formulate_idea(
            cz,
            idea_id="bad-idea",
            target_skill="comic-pages",
            phase_candidate="idea-micro-probe",
            hypothesis="Use strands optimizer inside chamuyo playbook.",
            failure_mode_prevented="leak test",
            counter_balance="keep clean",
            micro_probes=["probe 1"],
        )

    added = formulate_idea(
        cz,
        idea_id="idea-custom-comic-unity",
        target_skill="comic-pages",
        phase_candidate="art-is-story-architecture",
        hypothesis="Keep characters inside the chosen graphic grammar across all panels.",
        failure_mode_prevented="Stock cartoon faces pasted over textured backdrops.",
        counter_balance="Preserve instant facial readability and expression clarity.",
        micro_probes=["probe 1", "probe 2"],
    )
    assert added["id"] == "idea-custom-comic-unity"

    rep = run_prompt_hierarchy_cycle(CHAMUYO_ROOT, cz, repeats=4, escalate_t2=False)
    assert len(rep["tiers"]) == 5
    assert rep["ideas_probed"] >= 7
    assert rep["graduated_to_t2_count"] >= 6

    live = record_live_t1_probe_result(
        cz,
        idea_id="idea-custom-comic-unity",
        passed_probes=5,
        total_probes=5,
        learning_note="5/5 live T1 probes passed cleanly.",
    )
    assert live["pass_pow_3"] == 1.0
    assert live["tier_status"] == "T2"


def test_story_sparks_audit_catches_graveyard_cliches_and_rewards_5_collisions():
    bad = "1. A secret library opens at midnight. 2. A clockmaker stops time in a quiet village."
    bad_res = story_sparks_audit(bad)
    assert bad_res["passed"] is False
    assert bad_res["veto_fired"] is True
    assert len(bad_res["graveyard_hits"]) >= 2

    good = "\n".join([
        "1. **Municipal Pigeon Census + 1984 Ferry Customs** | Style: Field Report | Genre: Farce | Resolution: Inverted Punchline",
        "2. **Thermal Receipt Audit + Flooded Subway Bazaar** | Style: Epistolary | Genre: Weird Realism | Resolution: Unresolved Echo",
        "3. **Scooter Mechanic + Monsoon Kite Duel** | Style: Oral Fable | Genre: Mythic Road | Resolution: Bittersweet Trade",
        "4. **Dentist Waiting Room + Stolen Orchestra Timpani** | Style: Screwball Patter | Genre: Heist | Resolution: Escalating Chain-Reaction",
        "5. **Salt-Flat Weather Balloon + Midnight Laundromat** | Style: Hardboiled Micro | Genre: Intimate Mystery | Resolution: Quiet Axis Shift",
        "Pick #1–#5 to launch into a story or comic, or splice Style of #2 + Setting of #4 + Resolution of #1.",
    ])
    good_res = story_sparks_audit(good)
    assert good_res["passed"] is True
    assert good_res["veto_fired"] is False
    assert good_res["score"] == 1.0
