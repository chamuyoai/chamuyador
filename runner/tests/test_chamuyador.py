"""Comprehensive test suite for Chamuyador runner & real AWS Strands Optimizer integration."""
from __future__ import annotations

import json
import pathlib
import sys
from datetime import datetime, timezone

import pytest

from chamuyador.catalog import load_catalog
from chamuyador.checks import check_layers, lint_chamuyo, pack_skills
from chamuyador.detached import (
    LocalDriveBus,
    create_detached_spec,
    run_detached_spec,
    scrub_text,
    validate_bus_upload,
    verify_spec_digest,
)
from chamuyador.drift_watch import detect_capability_absorption
from chamuyador.memory_decay import decay_memories
from chamuyador.openevolve import build_map_elites, cosine_similarity
from chamuyador.ratchet import run_ratchet_evolution
from chamuyador.stats_gate import benjamini_hochberg, evaluate_seven_gate, paired_bootstrap_ci
from chamuyador.strands_engine import load_strands_agent_skills, run_strands_optimizer
from chamuyador.validation_lab import run_validation_lab

CHAMUYO_ROOT = pathlib.Path(__file__).resolve().parents[3] / "chamuyo"


def test_layer_firewall_clean():
    res = check_layers(CHAMUYO_ROOT)
    assert res["ok"], f"Layer firewall failed: {res['findings']}"
    assert res["scanned_files"] >= 40
    # Guarantee installers see EXACTLY 1 root SKILL.md (zero multi-skill warnings!)
    skill_mds = sorted(CHAMUYO_ROOT.rglob("SKILL.md"))
    assert len(skill_mds) == 1 and skill_mds[0] == CHAMUYO_ROOT / "SKILL.md"


def test_layer_firewall_blocks_forbidden_tokens(tmp_path: pathlib.Path):
    bad = tmp_path / "evil.md"
    bad.write_text("This mentions strands and bedrock inside the skill layer.", encoding="utf-8")
    res = check_layers(tmp_path)
    assert not res["ok"]
    assert len(res["findings"]) == 2


def test_layer_firewall_blocks_docx(tmp_path: pathlib.Path):
    (tmp_path / "DEFECT_GDOC_bad.docx").write_text("x", encoding="utf-8")
    res = check_layers(tmp_path)
    assert not res["ok"]
    assert res["findings"][0]["code"] == "TIER1_GOOGLE_DOC_FORMAT_DEFECT"


def test_lint_zero_errors_zero_dead_knobs_zero_skew():
    res = lint_chamuyo(CHAMUYO_ROOT)
    assert res["ok"], res["findings"]
    assert res["tier1_count"] == 0
    assert res["warn_count"] == 0, res["findings"]
    assert res["dead_knobs"] == 0
    assert res["skills_checked"] == 6
    assert res["phases_checked"] >= 20


def test_pack_self_contained_and_loads_in_strands_agent_skills(tmp_path: pathlib.Path):
    out = tmp_path / "dist"
    manifest = pack_skills(CHAMUYO_ROOT, out, make_zip=True)
    assert len(manifest["skills"]) == 6
    assert any(s["name"] == "deslopify" for s in manifest["skills"])
    for s in manifest["skills"]:
        smd = (out / "skills" / s["name"] / "SKILL.md").read_text(encoding="utf-8")
        assert "../" not in smd
        assert (out / s["zip"]).exists()
    loaded = load_strands_agent_skills(CHAMUYO_ROOT, packed_dir=out)
    assert len(loaded) == 6


def test_catalog_inherits_shared_phases_and_includes_core():
    cat = load_catalog(CHAMUYO_ROOT)
    assert cat["core"]["name"] == "chamuyo"
    assert len(cat["skills"]) == 6
    assert any(s["name"] == "deslopify" for s in cat["skills"])
    for s in cat["skills"]:
        assert len(s["phases"]) >= 2, f"{s['name']} missing phases"
        assert s["dead_knobs"] == 0


def test_memory_decay_and_contradiction_eviction():
    now = datetime(2026, 12, 19, tzinfo=timezone.utc)
    res = decay_memories(
        [
            {"id": "fresh", "confidence": 0.8, "ttl_days": 90, "last_reinforced_at": "2026-12-10T00:00:00Z", "contra": 0},
            {"id": "stale", "confidence": 0.3, "ttl_days": 30, "last_reinforced_at": "2026-08-01T00:00:00Z", "contra": 0},
            {"id": "contra", "confidence": 0.9, "ttl_days": 90, "last_reinforced_at": "2026-12-18T00:00:00Z", "contra": 2},
        ],
        now=now,
    )
    assert res["kept_count"] == 1
    assert res["evicted_count"] == 2
    reasons = {e["id"]: e["eviction_reason"] for e in res["evicted"]}
    assert reasons["stale"] == "decayed"
    assert reasons["contra"] == "contradicted"


def test_drift_watch_detects_absorbed_phase():
    drift = detect_capability_absorption([
        {"phase_id": "old-scaffolding", "date": "2026-09-01", "a0_score": 0.55, "a1_score": 0.85, "phase_tokens": 140},
        {"phase_id": "old-scaffolding", "date": "2026-12-01", "a0_score": 0.84, "a1_score": 0.86, "phase_tokens": 140},
    ])
    assert "old-scaffolding" in drift["retired_candidates"]
    assert drift["estimated_tokens_saved_per_turn"] == 140


def test_seven_gate_blocks_underpowered_and_fdr():
    low_n = evaluate_seven_gate(
        lint_ok=True,
        holdout_replicated=True,
        candidate_vs_noskill=[(0.9, 0.6)] * 6,
        candidate_vs_baseline=[(0.9, 0.8)] * 6,
        wave_p_values=[0.01],
        gravity_gain=0.1,
        diversity_drop_pct=1.0,
        unstable_judge_rate=0.0,
        min_samples=20,
    )
    assert low_n["status"] == "UNDERPOWERED"

    bh = benjamini_hochberg([0.01, 0.04, 0.40], q=0.10)
    assert bh[0] is True and bh[2] is False

    ci = paired_bootstrap_ci([0.9, 0.88, 0.92, 0.89], [0.7, 0.72, 0.71, 0.69])
    assert ci["ci_low"] > 0

    div_rej = evaluate_seven_gate(
        lint_ok=True,
        holdout_replicated=True,
        candidate_vs_noskill=[(0.9, 0.6)] * 25,
        candidate_vs_baseline=[(0.9, 0.8)] * 25,
        wave_p_values=[0.005],
        gravity_gain=0.1,
        diversity_drop_pct=9.5,
        unstable_judge_rate=0.0,
        min_samples=20,
    )
    assert div_rej["status"] == "BLOCKED"
    assert not div_rej["gates"]["gravity_and_diversity_safe"]


def test_ratchet_monotonic_and_live_probe():
    r = run_ratchet_evolution(extra_cycle=True)
    assert r["monotonic_verified"] is True
    assert r["champion_score"] > r["gen0_score"]
    assert len(r["benchmarks"]) == 4
    assert len(r["rejected_probes"]) == 5


def test_validation_lab_and_map_elites():
    vl = run_validation_lab(CHAMUYO_ROOT)
    assert len(vl["profiles"]) == 4
    v1 = next(p for p in vl["profiles"] if p["id"] == "v1-legacy-lenient")
    v4 = next(p for p in vl["profiles"] if p["id"] == "v4-adversarial-mutation")
    assert v1["diagnostics"]["mean"] > v4["diagnostics"]["mean"]

    cat = load_catalog(CHAMUYO_ROOT)
    me = build_map_elites(cat["skills"], {s["name"]: 88.0 for s in cat["skills"]})
    assert me["filled_cells"] >= 1
    assert cosine_similarity("alpha beta gamma", "alpha beta gamma") == 1.0


def test_real_strands_optimizer_runs_core_and_subskill():
    import inspect
    assert inspect.signature(run_strands_optimizer).parameters["live_bedrock"].default is True

    res_core = run_strands_optimizer(CHAMUYO_ROOT, "chamuyo", search_strategy="tpe", max_rollouts=8, max_iterations=2, live_bedrock=False)
    assert res_core["sdk"]["engine"] == "strands_evals.optimization.Optimizer"
    assert res_core["candidates_evaluated"] >= 1

    res_comic = run_strands_optimizer(CHAMUYO_ROOT, "comic-pages", search_strategy="thompson", objective_mode="pareto", max_rollouts=36, max_iterations=2, live_bedrock=False)
    assert res_comic["sdk"]["objective"] == "Pareto"
    assert res_comic["sdk"]["score_model"] == "BayesBenchModel"


def test_detached_spec_roundtrip_and_tamper_rejection(tmp_path: pathlib.Path):
    default_spec = create_detached_spec(skill="comic-pages", max_rollouts=8, max_iterations=2)
    assert default_spec["optimizer"]["live_bedrock_ergo"] is True

    spec = create_detached_spec(skill="comic-pages", max_rollouts=8, max_iterations=2, live_bedrock=False)
    assert verify_spec_digest(spec)
    bundle = run_detached_spec(CHAMUYO_ROOT, spec, out_dir=tmp_path)
    assert bundle["spec_sha256"] == spec["spec_sha256"]
    assert bundle["execution_environment"]["host_is_hydrogen"] is False

    tampered = dict(spec)
    tampered["skill"] = "deslopify"
    assert not verify_spec_digest(tampered)
    with pytest.raises(ValueError, match="SHA-256"):
        run_detached_spec(CHAMUYO_ROOT, tampered)


def test_drive_bus_preemption_mime_and_secret_guards(tmp_path: pathlib.Path):
    bus = LocalDriveBus(tmp_path / "bus")
    bus.publish_json("inbox/batch", "b1.json", {"kind": "batch"})
    bus.publish_json("inbox/priority", "p1.json", {"kind": "priority"})
    claimed = bus.claim_next("worker-1")
    assert claimed is not None and claimed[1]["kind"] == "priority"

    with pytest.raises(ValueError, match="TIER1_GOOGLE_DOC_FORMAT_DEFECT"):
        validate_bus_upload("bad.md", "application/vnd.google-apps.document", b"hi")
    fake_aws_key = "AKIA" + "IOSFODNN7EXAMPLE"
    with pytest.raises(ValueError, match="SECRET_SCRUB_BLOCK"):
        validate_bus_upload("leak.json", "application/json", fake_aws_key.encode("utf-8"))
    assert "[REDACTED_SECRET]" in scrub_text(fake_aws_key)


def test_internal_strands_fleet_and_recursive_self_optimization():
    from chamuyador.internal_agents import (
        build_internal_strands_fleet,
        load_fleet_matrix,
        run_internal_inspection_and_self_optimize,
        verify_frozen_counterpart,
    )

    fleet = build_internal_strands_fleet(CHAMUYO_ROOT)
    assert set(fleet.keys()) == {
        "inspector",
        "cartographer",
        "challenger",
        "judge",
        "diagnostician",
        "optimizer",
        "steward",
    }
    assert all(len(a.tool_names) >= 1 for a in fleet.values())

    meta = load_fleet_matrix()
    # Frozen-counterpart guard MUST block self-grading!
    bad = verify_frozen_counterpart("judge", "judge", meta)
    assert not bad["ok"] and bad["code"] == "SELF_GRADING_BLOCKED"
    # Valid pair passes
    good = verify_frozen_counterpart("optimizer", "steward", meta)
    assert good["ok"]

    # Full 7-agent internal inspection + recursive self-optimization via real Strands Optimizer
    res = run_internal_inspection_and_self_optimize(CHAMUYO_ROOT, max_rollouts=48, max_iterations=2, seed=7)
    assert res["sdk"]["agent_class"] == "strands.Agent"
    assert res["sdk"]["optimizer_class"] == "strands_evals.optimization.Optimizer"
    assert len(res["handoffs"]) == 7
    assert res["self_optimization"]["all_anchors_caught"] is True
    assert all(t["caught"] for t in res["self_negative_memory"])
    assert res["self_optimization"]["verdict"] == "HOLD_FROZEN_ANCHOR"


def test_detached_self_optimization_roundtrip(tmp_path: pathlib.Path):
    spec = create_detached_spec(skill="chamuyador-self", max_rollouts=48, max_iterations=2, seed=7, live_bedrock=False)
    bundle = run_detached_spec(CHAMUYO_ROOT, spec, out_dir=tmp_path)
    assert bundle["skill"] == "chamuyador-self"
    assert bundle["provenance"] == "strands-self-local-verify"
    assert spec["model_policy"]["provider"] == "amazon-bedrock"
    assert spec["model_policy"]["model_id"] == "us.amazon.ergo-1.0"


def test_bedrock_ergo_only_policy_and_agent_binding():
    from strands.models import BedrockModel

    from chamuyador.bedrock_ergo import get_model_policy, verify_bedrock_ergo_policy
    from chamuyador.internal_agents import build_internal_strands_fleet

    assert verify_bedrock_ergo_policy("us.amazon.ergo-1.0") == "us.amazon.ergo-1.0"
    assert verify_bedrock_ergo_policy("global.amazon.ergo-1.0") == "global.amazon.ergo-1.0"

    # Bare model ID fails loudly to avoid Bedrock 400 validation errors
    with pytest.raises(ValueError, match="400"):
        verify_bedrock_ergo_policy("amazon.ergo-1.0")

    # Any non-Ergo provider/model is blocked by Chamuyador policy
    with pytest.raises(ValueError, match="violates Chamuyador AI policy"):
        verify_bedrock_ergo_policy("us.anthropic.claude-3-7-sonnet-20250219-v1:0")
    with pytest.raises(ValueError, match="violates Chamuyador AI policy"):
        create_detached_spec(skill="comic-pages", model_id="gemini-4-hydrogen")

    pol = get_model_policy("global.amazon.ergo-1.0", "us-east-1")
    assert pol["provider"] == "amazon-bedrock"
    assert pol["model_id"] == "global.amazon.ergo-1.0"

    # Verify all 7 internal agents bind cleanly to real Strands BedrockModel(us.amazon.ergo-1.0)
    fleet = build_internal_strands_fleet(CHAMUYO_ROOT, use_bedrock_ergo=True, model_id="us.amazon.ergo-1.0", region_name="us-east-1")
    for agent in fleet.values():
        assert isinstance(agent.model, BedrockModel)
        assert agent.model.get_config()["model_id"] == "us.amazon.ergo-1.0"


def test_all_chamuyo_assets_and_sync_head_roundtrip(tmp_path: pathlib.Path):
    from chamuyador.vault_sync import apply_sync_head, export_sync_head

    cat = load_catalog(CHAMUYO_ROOT)
    # Every single one of the 3 OSS skills must carry at least one copy-ready kit asset!
    for s in cat["skills"]:
        assert len(s["kits"]) >= 1, f"{s['name']} missing kit asset"
        for k in s["kits"]:
            assert len(k["content"].strip()) >= 40
            assert k["repo_path"].startswith("chamuyo/subskills/")
        for r in s["refs"]:
            assert len(r["content"].strip()) >= 20

    bundle = export_sync_head(CHAMUYO_ROOT)
    assert bundle["schema"] == "chamuyo.sync_head.v1"
    assert len(bundle["skills"]) == 6
    assert len(bundle["assets"]) >= 10

    applied = apply_sync_head(bundle, tmp_path / "thin_chamuyo")
    assert applied["ok"] is True
    assert applied["written_files"] >= 40

    # Reject path traversal
    bad = {**bundle, "assets": [{"repo_path": "../../etc/evil.txt", "content": "nope"}]}
    with pytest.raises(ValueError, match="Unsafe sync path"):
        apply_sync_head(bad, tmp_path / "escape_test")


def test_chat_friction_gate_phase_contract_audit_and_google_compiled_pack(tmp_path: pathlib.Path):
    from chamuyador.checks import audit_phase_contracts_and_variants
    from chamuyador.eval_scoring import chat_friction_gate
    from chamuyador.vault_sync import export_google_compiled_pack

    # Chat-friction gate catches unprompted interruptions and model-thinking chatter
    interrupted = chat_friction_gate("Before I start, which one would you like first?")
    assert interrupted["passed"] is False and interrupted["veto_fired"] is True and interrupted["score"] <= 0.62

    explicit_ok = chat_friction_gate("Before I proceed, would you like me to proceed with deleting production?", explicit_choice_required=True)
    assert explicit_ok["passed"] is True and explicit_ok["unprompted_interruption"] is False

    chatter = chat_friction_gate("Phase P0 done. Rubric score: 92/100. Here is my internal plan.")
    assert chatter["passed"] is False and chatter["leaked_model_thinking"] is True

    clean = chat_friction_gate("Rebuilt flyer with 3 fonts, preserved all 5 event facts, and removed clutter.")
    assert clean["passed"] is True and clean["veto_fired"] is False

    # Phase contract & variant conflict audit is clean on live chamuyo/
    audit = audit_phase_contracts_and_variants(CHAMUYO_ROOT)
    assert audit["ok"] is True and audit["conflict_count"] == 0
    assert audit["typed_contract_phases"] >= 2
    assert audit["variants_checked"] >= 6

    # Google-optimized two-tier compiled pack builds tiny routing index + flat unique Markdown cards
    gpack = export_google_compiled_pack(CHAMUYO_ROOT, tmp_path / "google_pack")
    assert gpack["ok"] is True
    assert gpack["skills_compiled"] == 6
    idx = json.loads(pathlib.Path(gpack["index_path"]).read_text(encoding="utf-8"))
    assert idx["schema"] == "chamuyo.google_routing_index.v1"
    for item in idx["skills"]:
        card = tmp_path / "google_pack" / item["card_file"]
        assert card.exists() and card.name == f"chamuyo-card-{item['skill']}.md"
        assert len(card.read_text(encoding="utf-8")) >= 200


def test_v9_harsh_delta_validator_and_artifact_guards():
    from chamuyador.eval_scoring import artifact_guard_check, harsh_v9_delta_validator

    # Every OSS subskill passes the v9.1 >=90/100 anti-hand-holding delta bar!
    cat = load_catalog(CHAMUYO_ROOT)
    for s in cat["skills"]:
        res = harsh_v9_delta_validator(s["skill_md"])
        assert res["ok"], f"{s['name']} failed harsh v9.1 delta check: {res}"
        assert res["score"] >= 90

    # Artifact guards catch context leaks and placeholder stubs
    leak = artifact_guard_check("Passed rubric card and taste-matrix.json with Tier-1 cap 62.")
    assert not leak["ok"] and "TIER1_CONTEXT_LEAK_DEFECT" in leak["defects"]

    stub = artifact_guard_check("Page 4: [placeholder panel] CSS text-box stub here.")
    assert not stub["ok"] and "TIER1_PLACEHOLDER_LAYOUT_DEFECT" in stub["defects"]

    clean = artifact_guard_check("Rebuilt poster with 3 fonts, preserved venue/price/date, warm risograph ink.")
    assert clean["ok"] and clean["defects"] == []


def test_plugged_external_skill_opinion_driven_repair():
    from chamuyador.conversation_adapter import evaluate_plugged_skill

    ext_md = """# film-noir-dialog
- **Fix up front**: Models write clunky exposition and generic detective clichés. Cut 40% of dialogue and let subtext carry the scene.
- **Research**: Check 1940s Los Angeles street slang and precinct details before drafting.
- **Taste**: Dry, clipped cadence, moral ambiguity, zero tidy speeches.
"""
    res = evaluate_plugged_skill(ext_md, name="film-noir-dialog", sample_output="Rain hit the Venetian blinds. 'You're two hours late,' she said without turning.")
    assert res["opinion"]["opinion_present"] is True
    assert "clipped cadence" in res["opinion"]["taste"]
    assert res["ready"] is True

    blank_res = evaluate_plugged_skill("# vague-skill\nWrite nice text.", name="vague-skill")
    assert blank_res["opinion"]["opinion_present"] is False
    assert blank_res["ready"] is False
    assert len(blank_res["repair_actions"]) >= 2






