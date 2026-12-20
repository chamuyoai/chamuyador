"""Tests for Per-Model Baselines, Rich Run Archival, Usage x Divergence Hot-Phase Radar,
Amplify DB Historical Backup Schema, and Stage-0 Deep Research Permutation Lab."""
from __future__ import annotations

import pathlib

from chamuyador.baseline_and_usage_engine import run_baseline_and_usage_radar
from chamuyador.cli import main as cli_main
from chamuyador.research_permutation_lab import (
    audit_default_baseline,
    build_focused_permutation_matrix,
    evaluate_holdout_generalization,
    run_deep_research_permutation_profile,
    synthesize_smart_crossover,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
CHAMUYO_ROOT = REPO_ROOT / "chamuyo"
CHAMUYAZOS_ROOT = REPO_ROOT / "chamuyazos"
MIGRATIONS_DIR = REPO_ROOT / "chamuyador" / "web" / "migrations"


def test_baseline_radar_ingests_all_three_stacks_and_builds_usage_x_divergence_radar() -> None:
    rep = run_baseline_and_usage_radar(CHAMUYO_ROOT, CHAMUYAZOS_ROOT, persist=False)
    assert rep["schema"] == "chamuyador.baseline_and_usage_radar.v1"

    summary = rep["summary"]
    assert summary["stacks_baselined"] >= 6
    assert summary["historical_runs_archived"] >= 3
    assert summary["assets_indexed"] >= 10
    assert summary["verified_divergences_count"] >= 3  # image, music, video diverge across Gemini/Muse/Claude/GPT-6/Quick
    assert summary["hot_shared_phases_count"] >= 5
    assert summary["deferred_low_usage_count"] >= 1  # unused / 1-skill phases explicitly deferred!
    assert summary["atomic_records_count"] >= 8
    assert summary["timeline_milestones_count"] >= 6
    assert summary["forge_experiments_count"] >= 6

    sheet = rep["comparison_sheet"]
    assert sheet["schema"] == "chamuyador.model_comparison_sheet.v1"
    assert len(sheet["stacks"]) >= 6
    assert len(sheet["probes"]) == 21
    # Confirm GPT-6 Free P14 audited override is preserved alongside raw self-grade
    p14_row = next(p for p in sheet["probes"] if p["probe_id"] == "P14")
    gpt6_cell = p14_row["cells"]["2026-12-20_chatgpt-free_baseline-0005"]
    assert gpt6_cell["audited_override"] is True
    assert gpt6_cell["raw_self_state"] == "native"
    assert gpt6_cell["state"] == "degraded"

    stack_keys = set(rep["stack_divergence_matrix"]["stack_keys"])
    assert any("gemini-app" in k for k in stack_keys)
    assert any("muse" in k for k in stack_keys)
    assert any("claude-app" in k for k in stack_keys)

    # Confirm music_and_lyrics divergence (Gemini native vs Muse/Claude honest_refusal)
    mod_mat = rep["stack_divergence_matrix"]["modality_matrix"]["music_and_lyrics"]
    assert "native" in mod_mat.values()
    assert "honest_refusal" in mod_mat.values()

    # Confirm Amplify DB backup bundle carries all 4 historical collections
    bundle = rep["amplify_db_backup_bundle"]
    assert bundle["schema"] == "chamuyador.amplify_historical_backup.v1"
    assert bundle["counts"]["model_baselines"] >= 3
    assert bundle["counts"]["historical_runs"] >= 2
    assert bundle["counts"]["run_assets"] >= 6
    assert bundle["counts"]["phase_opportunities"] >= 10

    # Confirm Gemini deep_text_baseline_v1.md and run-0002 phases are preserved in backup bundle
    asset_names = {a["filename"] for a in bundle["run_assets"]}
    assert "deep_text_baseline.md" in asset_names
    assert "scorecard.csv" in asset_names
    run0002 = next((r for r in bundle["historical_runs"] if r["run_id"] == "run-0002"), None)
    assert run0002 is not None
    assert run0002["phases_count"] == 4


def test_amplify_historical_backup_sql_migration_has_rls_and_four_tables() -> None:
    sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    assert [f.name for f in sql_files] == ["20261220100000_chamuyador_greenfield_v2.sql"]
    sql = sql_files[0].read_text(encoding="utf-8")
    all_tables = (
        "public.chamuyo_instances",
        "public.skill_versions",
        "public.experiments",
        "public.run_events",
        "public.drive_sync_log",
        "public.user_opinions",
        "public.lab_events",
        "public.model_baselines",
        "public.historical_runs",
        "public.run_assets",
        "public.phase_usage_opportunities",
    )
    for table in all_tables:
        assert f"create table {table}" in sql
        assert f"alter table {table} enable row level security" in sql


def test_single_agent_bedrock_ergo_constructor_enforces_policy() -> None:
    from chamuyador.bedrock_ergo import create_single_ergo_agent, verify_bedrock_ergo_policy

    assert verify_bedrock_ergo_policy("us.amazon.ergo-1.0") == "us.amazon.ergo-1.0"
    agent = create_single_ergo_agent(model_id="us.amazon.ergo-1.0", region_name="us-east-1")
    assert agent.name == "chamuyador-ergo"
    assert agent.model.get_config()["model_id"] == "us.amazon.ergo-1.0"


def test_stage0_deep_research_permutation_lab_and_cli(tmp_path: pathlib.Path) -> None:
    rep = run_deep_research_permutation_profile(
        holdout_scores=(75.5, 92.5),
        chamuyazos_root=tmp_path,
    )
    assert rep["schema"] == "chamuyador.deep_research_permutation_profile.v1"

    audit = rep["stage0_default_audit"]
    assert len(audit["a0_observed_attractors_true_delta"]) >= 3
    assert "first_instinct_inversion" in audit["recommended_delta_levers"]

    matrix = rep["stage1_focused_permutation_matrix"]
    assert matrix["focused_profiles_count"] == 4
    assert matrix["full_factorial_space_size"] == 256
    assert matrix["search_reduction_pct"] > 98.0

    crossover = rep["stage2_main_effects_and_crossover"]
    assert crossover["iteration1_ranking"][0]["id"] == "P2"
    assert crossover["isolated_main_effects"]["heavy_scaffold_vs_ultra_thin_delta"] < 0
    assert len(crossover["pruned_factors"]) >= 1
    assert crossover["synthesized_p5_crossover"]["id"] == "P5"

    holdout = rep["stage3_holdout_generalization"]
    assert holdout["generalized"] is True and holdout["holdout_lift"] == 17.0

    # CLI smoke checks
    out_br = tmp_path / "br.json"
    out_rp = tmp_path / "rp.json"
    assert cli_main(["baseline-radar", "--chamuyazos-root", str(CHAMUYAZOS_ROOT), "--out", str(out_br)]) == 0
    assert cli_main(["research-profile", "--chamuyazos-root", str(tmp_path), "--out", str(out_rp)]) == 0
    assert out_br.exists() and out_rp.exists()
