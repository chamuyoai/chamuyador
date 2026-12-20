"""Closed-Loop Strands Subskill Evolution Engine: Learn -> Mutate -> Apply -> Re-Check -> Ratchet.

Turns Chamuyador from a read-only evaluator into a guarded self-evolution loop:
  1. Baseline audit (pure stdlib `local_check.py` + `lint_chamuyo` + Strands `Cascade` + `Experiment`).
  2. Real AWS Strands `Optimizer` run (`Alternate` over `TPE`/`Thompson` knobs + `ChamuyoLearningsProposer`
     and/or `Reflection(BedrockModel('us.amazon.ergo-1.0'))` over `FileText` playbooks & phases).
  3. Guarded apply with `.bak` backups to `chamuyazos/data/runs/backups/`, enforcing Layer Firewall,
     `aim:`/`tenets:` preservation, and zero dead knobs.
  4. Full on-disk re-check (`local_check.py`, `check_layers`, `lint_chamuyo`, `run_cascade_check`,
     `run_strands_evaluation`, `load_strands_agent_skills`, `evaluate_plugged_skill`).
  5. Monotonic ratchet decision: KEEP + log firewall-clean learning to `evolution-ledger.md` if
     and only if every Tier-1 gate passes AND measurable improvement holds; else automatic rollback
     and negative-memory logging.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import shutil
import sys
from datetime import datetime, timezone
from typing import Any

from .catalog import load_catalog
from .checks import (
    BANNED_LAYER_RE,
    check_layers,
    lint_chamuyo,
    parse_frontmatter,
    resolve_subskills_dir,
    subskill_playbook_path,
)
from .conversation_adapter import evaluate_plugged_skill, extract_skill_opinion
from .strands_cascade import run_cascade_check
from .strands_engine import load_strands_agent_skills, run_strands_optimizer
from .strands_eval_suite import run_strands_evaluation

DEFAULT_CHAMUYAZOS = pathlib.Path(__file__).resolve().parents[3] / "chamuyazos"


def _run_stdlib_local_check(chamuyo_root: pathlib.Path) -> dict[str, Any]:
    """Invoke `chamuyo/scripts/local_check.py` in-process without writing bytecode inside `chamuyo/`."""
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("chamuyo_local_check_mod", chamuyo_root / "scripts" / "local_check.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.run_local_check(chamuyo_root, runtime_target="local")
    finally:
        sys.dont_write_bytecode = prev


def _snapshot_skill_metrics(chamuyo_root: pathlib.Path, skill_name: str, seed: int = 42) -> dict[str, Any]:
    """Capture complete local + Strands state of a subskill on disk."""
    local_res = _run_stdlib_local_check(chamuyo_root)
    layer = check_layers(chamuyo_root)
    lint = lint_chamuyo(chamuyo_root)
    cat = load_catalog(chamuyo_root)
    eval_rep = run_strands_evaluation(chamuyo_root, skill=skill_name, seed=seed)
    sr = eval_rep["skill_reports"][0] if eval_rep["skill_reports"] else {}

    if skill_name == "chamuyo":
        pb_text = (chamuyo_root / "SKILL.md").read_text(encoding="utf-8")
        plugged = None
        cascade_row = None
        typed_phases = 0
        total_phases = 5
    else:
        sdir = resolve_subskills_dir(chamuyo_root) / skill_name
        pb_text = subskill_playbook_path(sdir).read_text(encoding="utf-8")
        plugged = evaluate_plugged_skill(pb_text, name=skill_name)
        s_entry = next(s for s in cat["skills"] if s["name"] == skill_name)
        cascade = run_cascade_check([s_entry], chamuyo_root=chamuyo_root)
        cascade_row = cascade["rows"][0] if cascade["rows"] else None
        total_phases = len(s_entry["phases"])
        typed_phases = 0
        for pid in s_entry["phases"]:
            pf = chamuyo_root / "shared" / "phases" / f"{pid}.md"
            if pf.exists():
                pmeta, _ = parse_frontmatter(pf.read_text(encoding="utf-8"))
                if all(k in pmeta for k in ("requires", "emits", "shelf_life")):
                    typed_phases += 1

    return {
        "local_check_ok": bool(local_res["ok"]),
        "local_routing_accuracy": local_res["routing_smoke"]["accuracy"],
        "local_dead_knobs": local_res["dead_knobs"],
        "layer_ok": bool(layer["ok"]),
        "lint_ok": bool(lint["ok"]),
        "lint_tier1": lint["tier1_count"],
        "lint_warns": lint["warn_count"],
        "untagged_hard_caps": lint["restriction_audit"]["untagged_hard_cap_count"],
        "playbook_words": len(pb_text.split()),
        "typed_phases": typed_phases,
        "total_phases": total_phases,
        "strands_overall_score": sr.get("overall_score", 0.0),
        "strands_sample_cases": sr.get("sample_case_scores", []),
        "cascade": cascade_row,
        "plugged_ready": plugged["ready"] if plugged else True,
        "delta_score": plugged["delta_validation"]["score"] if plugged else 100,
        "opinion_aim": plugged["opinion"]["aim"] if plugged else "core",
        "opinion_tenets": plugged["opinion"]["tenets"] if plugged else [],
    }


def _set_json_pointer(doc: dict[str, Any], pointer: str, value: Any) -> None:
    parts = [p for p in pointer.lstrip("/").split("/") if p]
    cur: Any = doc
    for p in parts[:-1]:
        cur = cur[p]
    cur[parts[-1]] = value


def _append_clean_ledger_entry(
    chamuyo_root: pathlib.Path,
    skill_name: str,
    learning_note: str,
    before_score: float,
    after_score: float,
) -> bool:
    """Append a strictly Layer-Firewall-clean learning entry to `evolution-ledger.md`."""
    if skill_name == "chamuyo":
        return False
    ledger = resolve_subskills_dir(chamuyo_root) / skill_name / "evolution-ledger.md"
    if not ledger.exists():
        return False
    # Sanitize against any Layer Firewall banned token before touching chamuyo/
    clean_note = BANNED_LAYER_RE.sub("refinement-engine", learning_note).strip()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"- **{stamp} (auto-refined)**: {clean_note} (verified score {before_score:.4f} -> {after_score:.4f})."
    existing = ledger.read_text(encoding="utf-8")
    if clean_note in existing:
        return False
    ledger.write_text(existing.rstrip() + "\n" + entry + "\n", encoding="utf-8")
    return True


def evolve_subskill(
    chamuyo_root: pathlib.Path,
    skill_name: str,
    *,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    apply: bool = False,
    live_bedrock: bool = False,
    search_strategy: str = "tpe",
    objective_mode: str = "weighted",
    max_rollouts: int = 60,
    max_iterations: int = 4,
    seed: int = 42,
    force_inject_defect_for_rollback_test: bool = False,
) -> dict[str, Any]:
    """Run the full closed-loop Learn -> Mutate -> Apply -> Re-Check -> Keep/Rollback cycle on one skill."""
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    before = _snapshot_skill_metrics(chamuyo_root, skill_name, seed=seed)

    # Stage 2: Execute real AWS Strands Optimizer (`Alternate` over knobs + text/phases)
    opt_res = run_strands_optimizer(
        chamuyo_root,
        skill_name,
        search_strategy=search_strategy,
        objective_mode=objective_mode,
        max_rollouts=max_rollouts,
        max_iterations=max_iterations,
        seed=seed,
        live_bedrock=live_bedrock,
        include_text=True,
    )

    file_updates: dict[str, dict[str, str]] = dict(opt_res.get("best_file_updates") or {})
    knob_updates: dict[str, dict[str, Any]] = dict(opt_res.get("best_knob_updates") or {})
    has_changes = bool(file_updates or knob_updates)
    proposed_improved = bool(opt_res.get("improved")) and has_changes

    decision = "DRY_RUN_CANDIDATE_READY" if proposed_improved else "NO_IMPROVEMENT_PROPOSED"
    applied_files: list[str] = []
    backups: dict[pathlib.Path, pathlib.Path] = {}
    rollback_reason: str | None = None
    after: dict[str, Any] = before
    agent_skills_ok = True
    ledger_updated = False

    if apply and (proposed_improved or force_inject_defect_for_rollback_test):
        bak_dir = chamuyazos_root / "data" / "runs" / "backups"
        bak_dir.mkdir(parents=True, exist_ok=True)

        # Collect all target files to back up BEFORE writing a single byte
        target_paths: list[pathlib.Path] = []
        for fmeta in file_updates.values():
            p = pathlib.Path(fmeta["path"]).resolve()
            if p not in target_paths:
                target_paths.append(p)
        for kmeta in knob_updates.values():
            p = pathlib.Path(kmeta["path"]).resolve()
            if p not in target_paths:
                target_paths.append(p)
        if force_inject_defect_for_rollback_test and skill_name != "chamuyo":
            pb = subskill_playbook_path(resolve_subskills_dir(chamuyo_root) / skill_name).resolve()
            if pb not in target_paths:
                target_paths.append(pb)

        for tp in target_paths:
            bak_path = bak_dir / f"{skill_name}-{tp.name}-{ts_tag}.bak"
            shutil.copy2(tp, bak_path)
            backups[tp] = bak_path

        try:
            # Apply FileText updates
            for fkey, fmeta in file_updates.items():
                tp = pathlib.Path(fmeta["path"]).resolve()
                tp.write_text(fmeta["content"], encoding="utf-8")
                applied_files.append(str(tp.relative_to(chamuyo_root)))

            # Apply JsonField updates
            grouped_json: dict[pathlib.Path, list[tuple[str, Any]]] = {}
            for kmeta in knob_updates.values():
                jp = pathlib.Path(kmeta["path"]).resolve()
                grouped_json.setdefault(jp, []).append((kmeta["pointer"], kmeta["new"]))
            for jp, ops in grouped_json.items():
                doc = json.loads(jp.read_text(encoding="utf-8"))
                for ptr, val in ops:
                    _set_json_pointer(doc, ptr, val)
                jp.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
                rel = str(jp.relative_to(chamuyo_root))
                if rel not in applied_files:
                    applied_files.append(rel)

            if force_inject_defect_for_rollback_test and skill_name != "chamuyo":
                pb = subskill_playbook_path(resolve_subskills_dir(chamuyo_root) / skill_name).resolve()
                pb.write_text(pb.read_text(encoding="utf-8") + "\n<!-- strands optimizer leak test -->\n", encoding="utf-8")

            # Stage 4: Full on-disk Re-Check after applying mutations!
            after = _snapshot_skill_metrics(chamuyo_root, skill_name, seed=seed)
            try:
                loaded = load_strands_agent_skills(chamuyo_root)
                agent_skills_ok = (skill_name == "chamuyo") or (skill_name in loaded)
            except Exception:
                agent_skills_ok = False

            # Verify immutable opinion preservation (`aim:` & `tenets:`)
            opinion_preserved = (
                after["opinion_aim"] == before["opinion_aim"]
                and len(after["opinion_tenets"]) >= len(before["opinion_tenets"])
            )

            # Stage 5: Monotonic Ratchet Decision
            gates_ok = (
                after["local_check_ok"]
                and after["layer_ok"]
                and after["lint_ok"]
                and after["lint_tier1"] == 0
                and after["lint_warns"] <= before["lint_warns"]
                and after["local_dead_knobs"] == 0
                and after["plugged_ready"]
                and agent_skills_ok
                and opinion_preserved
            )
            score_improved = after["strands_overall_score"] > before["strands_overall_score"]
            cascade_before = (before["cascade"] or {}).get("score", 0.0)
            cascade_after = (after["cascade"] or {}).get("score", 0.0)
            cascade_non_regressed = cascade_after >= cascade_before - 0.0005

            if gates_ok and score_improved and cascade_non_regressed:
                decision = "APPLIED_AND_VERIFIED"
                learning_note = opt_res.get("best_rationale") or f"Updated {', '.join(applied_files)}"
                ledger_updated = _append_clean_ledger_entry(
                    chamuyo_root,
                    skill_name,
                    learning_note,
                    before["strands_overall_score"],
                    after["strands_overall_score"],
                )
            else:
                reasons = []
                if not after["layer_ok"]:
                    reasons.append("LAYER_FIREWALL_VIOLATION")
                if not after["local_check_ok"]:
                    reasons.append("LOCAL_CHECK_FAILED")
                if not after["lint_ok"] or after["lint_tier1"] > 0:
                    reasons.append("LINT_TIER1_FAILED")
                if not after["plugged_ready"]:
                    reasons.append("PLUGGED_SKILL_GUARD_FAILED")
                if not agent_skills_ok:
                    reasons.append("STRANDS_AGENT_SKILLS_LOAD_FAILED")
                if not opinion_preserved:
                    reasons.append("OPINION_OR_TENETS_DRIFT")
                if not score_improved:
                    reasons.append(f"NO_SCORE_LIFT({before['strands_overall_score']:.4f}->{after['strands_overall_score']:.4f})")
                if not cascade_non_regressed:
                    reasons.append(f"CASCADE_REGRESSION({cascade_before:.4f}->{cascade_after:.4f})")
                rollback_reason = "; ".join(reasons)
                decision = "ROLLED_BACK"
                for tp, bak_path in backups.items():
                    shutil.copy2(bak_path, tp)
                # Re-verify restored state cleanly
                after = _snapshot_skill_metrics(chamuyo_root, skill_name, seed=seed)
                # Log rejection into negative memory so future cycles avoid repeating it
                neg_path = chamuyazos_root / "data" / "memory" / "negative-evolution.jsonl"
                neg_path.parent.mkdir(parents=True, exist_ok=True)
                with neg_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({
                        "ts": datetime.now(timezone.utc).isoformat(),
                        "skill": skill_name,
                        "decision": decision,
                        "reason": rollback_reason,
                        "rationale": opt_res.get("best_rationale", ""),
                        "files": applied_files,
                    }) + "\n")
        except Exception as exc:
            for tp, bak_path in backups.items():
                if bak_path.exists():
                    shutil.copy2(bak_path, tp)
            rollback_reason = f"EXCEPTION: {exc}"
            decision = "ROLLED_BACK"
            after = _snapshot_skill_metrics(chamuyo_root, skill_name, seed=seed)

    report = {
        "schema": "chamuyador.closed_loop_evolution.v1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "skill": skill_name,
        "apply_requested": apply,
        "live_bedrock": live_bedrock,
        "decision": decision,
        "rollback_reason": rollback_reason,
        "applied_files": applied_files,
        "ledger_updated": ledger_updated,
        "agent_skills_verified": agent_skills_ok,
        "before": before,
        "after": after,
        "deltas": {
            "strands_overall_score": round(after["strands_overall_score"] - before["strands_overall_score"], 4),
            "playbook_words": after["playbook_words"] - before["playbook_words"],
            "typed_phases": after["typed_phases"] - before["typed_phases"],
            "cascade_score": round(
                ((after["cascade"] or {}).get("score", 0.0)) - ((before["cascade"] or {}).get("score", 0.0)),
                4,
            ),
            "untagged_hard_caps": after["untagged_hard_caps"] - before["untagged_hard_caps"],
        },
        "strands_optimizer": {
            "provenance": opt_res["provenance"],
            "sdk": opt_res["sdk"],
            "improved": opt_res["improved"],
            "best_origin": opt_res["best_origin"],
            "best_rationale": opt_res["best_rationale"],
            "baseline_scores": opt_res["baseline_scores"],
            "best_scores": opt_res["best_scores"],
            "best_knob_updates": knob_updates,
            "best_file_summary": {
                k: {kk: vv for kk, vv in v.items() if kk != "content"}
                for k, v in file_updates.items()
            },
            "best_diff": opt_res["best_diff"],
            "test_comparison": opt_res["test_comparison"],
            "validation": opt_res["validation"],
        },
    }

    out_path = chamuyazos_root / "data" / "runs" / "evolution" / f"{skill_name}-latest.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def evolve_all_subskills(
    chamuyo_root: pathlib.Path,
    *,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    apply: bool = False,
    live_bedrock: bool = False,
    seed: int = 42,
) -> dict[str, Any]:
    """Run closed-loop Strands evolution across every subskill in `chamuyo/subskills/`."""
    cat = load_catalog(chamuyo_root)
    results = []
    for s in cat["skills"]:
        results.append(
            evolve_subskill(
                chamuyo_root,
                s["name"],
                chamuyazos_root=chamuyazos_root,
                apply=apply,
                live_bedrock=live_bedrock,
                seed=seed,
            )
        )
    return {
        "schema": "chamuyador.closed_loop_evolution_pack.v1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "apply_requested": apply,
        "skills_processed": len(results),
        "applied_count": sum(1 for r in results if r["decision"] == "APPLIED_AND_VERIFIED"),
        "rolled_back_count": sum(1 for r in results if r["decision"] == "ROLLED_BACK"),
        "results": results,
    }
