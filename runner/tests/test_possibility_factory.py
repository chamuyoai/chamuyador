"""Tests for the Possibility Factory, Evolving Creative Rubrics & Failure-Triggered 5-Iteration Cap."""
from __future__ import annotations

import pathlib

from chamuyador.checks import check_layers
from chamuyador.cli import main as cli_main
from chamuyador.possibility_factory import (
    DOMAIN_POSSIBILITY_POOLS,
    HARD_ITERATION_CAP,
    META_SYSTEM_INSPIRATIONS,
    anti_constriction_check,
    route_contextual_rubric,
    run_failure_triggered_optimization,
    run_possibility_factory_all,
    run_possibility_factory_genesis,
    score_cross_run_uniqueness,
    score_text_heavy_output,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
CHAMUYO_ROOT = REPO_ROOT / "chamuyo"


def test_possibility_factory_genesis_validates_five_rubrics_and_five_phases_for_all_subskills(tmp_path: pathlib.Path) -> None:
    report = run_possibility_factory_all(CHAMUYO_ROOT, chamuyazos_root=tmp_path, persist=True)
    assert report["schema"] == "chamuyador.possibility_factory_pack.v1"
    assert report["hard_iteration_cap"] == 5
    assert len(report["meta_system_inspirations"]) == len(META_SYSTEM_INSPIRATIONS)
    assert report["summary"]["skills_processed"] == 6
    assert report["summary"]["total_candidate_rubrics_validated"] == 30
    assert report["summary"]["total_candidate_phase_types_ideated"] == 30

    for item in report["skills"]:
        gen = item["genesis"]
        assert gen["ideation_pool_stats"]["candidate_rubrics_tested"] == 5
        assert gen["ideation_pool_stats"]["candidate_phase_types_generated"] == 5
        top = gen["rubric_meta_validation"][0]
        assert 0.0 < top["meta_score"] <= 1.0
        assert top["trap_caught"] is True
        assert top["mediocre_rejected"] is True
        assert top["ordering_ok"] is True
        assert top["risk_reward_delta"] > 0.4


def test_passing_output_triggers_zero_optimization_iterations(tmp_path: pathlib.Path) -> None:
    gen = run_possibility_factory_genesis(CHAMUYO_ROOT, "comic-pages")
    great_text = DOMAIN_POSSIBILITY_POOLS["comic-pages"]["calibration_probes"]["risky_great"]
    res = run_failure_triggered_optimization(
        CHAMUYO_ROOT,
        "comic-pages",
        great_text,
        chamuyazos_root=tmp_path,
        genesis=gen,
    )
    assert res["status"] == "PASSED_NO_OPTIMIZATION_NEEDED"
    assert res["triggered_optimization"] is False
    assert res["iterations_run"] == 0
    assert res["final_eval"]["passed"] is True


def test_failing_output_triggers_bounded_optimization_and_strict_cap_of_5(tmp_path: pathlib.Path) -> None:
    gen = run_possibility_factory_genesis(CHAMUYO_ROOT, "deslopify")
    slop_text = DOMAIN_POSSIBILITY_POOLS["deslopify"]["calibration_probes"]["a0_slop"]
    great_text = DOMAIN_POSSIBILITY_POOLS["deslopify"]["calibration_probes"]["risky_great"]

    # Case A: Fails Turn 1 -> recovers on live repair iteration 1 and early-stops!
    recovered = run_failure_triggered_optimization(
        CHAMUYO_ROOT,
        "deslopify",
        slop_text,
        repair_text_outputs=[great_text],
        chamuyazos_root=tmp_path,
        genesis=gen,
    )
    assert recovered["triggered_optimization"] is True
    assert recovered["status"] == "PASSED_AFTER_OPTIMIZATION"
    assert recovered["iterations_run"] == 1
    assert recovered["final_eval"]["passed"] is True
    assert recovered["score_delta"] > 0.5
    assert recovered["evolving_rubric"]["version"] >= 2

    # Case B: Never allow > 5 iterations in standard mode even if max_iterations=12 is passed!
    mediocre = DOMAIN_POSSIBILITY_POOLS["deslopify"]["calibration_probes"]["safe_mediocre"]
    capped = run_failure_triggered_optimization(
        CHAMUYO_ROOT,
        "deslopify",
        slop_text,
        repair_text_outputs=[mediocre] * 10,
        chamuyazos_root=tmp_path,
        mode="standard",
        max_iterations=12,
        genesis=gen,
    )
    assert capped["hard_iteration_cap"] == HARD_ITERATION_CAP == 5
    assert capped["iterations_run"] <= 5
    assert capped["status"] in ("HALTED_AT_5_ITERATION_CAP", "STOPPED_PLATEAU")

    # Case C: Explicit maintenance mode can exceed 5 if requested
    maint = run_failure_triggered_optimization(
        CHAMUYO_ROOT,
        "deslopify",
        slop_text,
        repair_text_outputs=[mediocre] * 7,
        chamuyazos_root=tmp_path,
        mode="maintenance",
        max_iterations=7,
        genesis=gen,
    )
    assert maint["hard_iteration_cap"] == 7


def test_bass_math_veto_and_cli_and_layer_firewall(tmp_path: pathlib.Path) -> None:
    gen = run_possibility_factory_genesis(CHAMUYO_ROOT, "bass-practice")
    trap_eval = score_text_heavy_output(
        "bass-practice",
        DOMAIN_POSSIBILITY_POOLS["bass-practice"]["calibration_probes"]["adversarial_trap"],
        gen["evolving_rubric"],
    )
    assert trap_eval["veto_fired"] is True
    assert "hard_bass_tab_fret_pitch_math" in trap_eval["failed_hard_checks"]

    out_json = tmp_path / "pf.json"
    rc = cli_main(["possibility-factory", "--skill", "all", "--chamuyazos-root", str(tmp_path), "--out", str(out_json)])
    assert rc == 0
    assert out_json.exists()

    # Verify our new portable contract inside chamuyo/shared/ passes the Layer Firewall with 0 leaks
    layer = check_layers(CHAMUYO_ROOT)
    assert layer["ok"] is True, f"Layer firewall violations: {layer['findings']}"


def test_contextual_rubric_router_and_anti_constriction_guard() -> None:
    gen = run_possibility_factory_genesis(CHAMUYO_ROOT, "comic-pages")
    base = gen["evolving_rubric"]
    assert "dialogue-banter" in gen["ideation_pool_stats"]["contextual_rubric_modes"]
    assert "caption-counterpoint" in gen["ideation_pool_stats"]["contextual_rubric_modes"]

    banter_rubric = route_contextual_rubric(
        "comic-pages",
        "Two night-shift subway clerks arguing over a live lobster in a violin case (banter comedy)",
        base,
    )
    assert banter_rubric["contextual_mode"] == "dialogue-banter"
    assert banter_rubric["min_spoken_words"] >= 90

    caption_rubric = route_contextual_rubric(
        "comic-pages",
        "Retired sign-painter whose dry internal monologue contradicts what his brush is painting",
        base,
    )
    assert caption_rubric["contextual_mode"] == "caption-counterpoint"

    # Starved 6-word telegrams get caught by anti_constriction_check
    starved = '- **MARA:** "Tag it perishable!"\n- **OTIS:** "No, musical instrument!"'
    starved_res = anti_constriction_check("comic-pages", starved, banter_rubric)
    assert starved_res["ok"] is False
    assert starved_res["dialogue_starved"] is True

    # Rich banter passes anti_constriction_check cleanly
    rich = "\n".join(
        f'- **SAL:** "Perishable food, section nine-C, you bag it before the rats unionize and start demanding dental benefits on turn {i}!"'
        for i in range(6)
    )
    rich_res = anti_constriction_check("comic-pages", rich, banter_rubric)
    assert rich_res["ok"] is True
    assert rich_res["dialogue_starved"] is False


def test_short_story_craft_contextual_routing_uniqueness_and_bass_hollow_svg_guard(tmp_path: pathlib.Path) -> None:
    # 1. Non-OSS short-story-craft Genesis + contextual routing across all 5 literary modes
    gen = run_possibility_factory_genesis(CHAMUYO_ROOT, "short-story-craft")
    base = gen["evolving_rubric"]
    modes = gen["ideation_pool_stats"]["contextual_rubric_modes"]
    assert {"chekhov-iceberg", "borges-uncanny", "saunders-satire-voice", "munro-time-artifact", "kishotenketsu-chorus"} <= set(modes)

    r_borges = route_contextual_rubric("short-story-craft", "A municipal cartographer finds an odd-Tuesday street in the tax roll", base)
    assert r_borges["contextual_mode"] == "borges-uncanny"
    r_kisho = route_contextual_rubric("short-story-craft", "A small coastal town's only ferry is replaced by a concrete bridge", base)
    assert r_kisho["contextual_mode"] == "kishotenketsu-chorus"

    # AI prose slop triggers Tier-1 veto on short-story-craft
    slop_eval = score_text_heavy_output(
        "short-story-craft",
        DOMAIN_POSSIBILITY_POOLS["short-story-craft"]["calibration_probes"]["a0_slop"],
        base,
    )
    assert slop_eval["veto_fired"] is True
    assert "hard_story_zero_ai_prose_and_moral_ending" in slop_eval["failed_hard_checks"]

    # 2. Cross-run uniqueness detects cloned outputs vs genuinely distinct voices
    cloned = score_cross_run_uniqueness([
        "Maren stood in the hardware store packing cardboard boxes of brass nails before the locksmith arrived.",
        "Maren stood in the hardware store packing cardboard boxes of brass nails before the locksmith came.",
    ])
    assert cloned["passed"] is False and cloned["max_pairwise_jaccard"] > 0.28

    distinct = score_cross_run_uniqueness([
        "At four-eighteen Dale unbolted Aunt Bea's cast-iron twine cutter while sleet hissed on Mill Street.",
        "INTERNAL MEMORANDUM #409-B: Block 412-Q materializes in the automated tax rolls only on odd-numbered Tuesdays.",
        "I stepped off the service elevator in cream loafers into sub-basement B2 where the 1958 Kewanee boiler groaned.",
    ])
    assert distinct["passed"] is True and distinct["max_pairwise_jaccard"] < 0.20

    # 3. EvalGen Criteria Drift Guard: hollow SVG stub in bass-practice triggers Tier-1 veto
    bp_gen = run_possibility_factory_genesis(CHAMUYO_ROOT, "bass-practice")
    hollow_bass = DOMAIN_POSSIBILITY_POOLS["bass-practice"]["calibration_probes"]["risky_great"].replace(
        "<line x1='20' y1='20' x2='300' y2='20'/><line x1='20' y1='40' x2='300' y2='40'/><line x1='20' y1='60' x2='300' y2='60'/><line x1='20' y1='80' x2='300' y2='80'/><circle cx='40' cy='80' r='6'/><circle cx='120' cy='80' r='6'/>",
        "<rect x='10' y='10' width='200' height='60'/>",
    )
    hollow_eval = score_text_heavy_output("bass-practice", hollow_bass, bp_gen["evolving_rubric"])
    assert hollow_eval["veto_fired"] is True
    assert "hard_bass_svg_not_hollow_stub" in hollow_eval["failed_hard_checks"]
