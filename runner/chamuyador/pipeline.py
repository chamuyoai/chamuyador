"""End-to-End Connected Chamuyador Pipeline & Host-Agnostic Opportunity Scheduler.

Chamuyador has ZERO knowledge of any specific host agent (it only speaks the shared `chamuyazos/`
mailbox and `chamuyazos/data/` logs). Every ~3 hours it:
  1. Reads live append-only `chamuyazos/data/flow/*.jsonl` (safe while conversations are active)
  2. Checks `chamuyazos/bus/outbox/proposals/` for local Chamuyo proposals/experiments (single-writer intake)
  3. Runs half-life TTL memory decay + contradiction eviction (`chamuyazos/data/memory/*.jsonl`)
  4. Verifies blind-maintenance guardrails (`.bak` backups, Layer Firewall, lint)
  5. Runs full AWS `strands_evals.Experiment` evaluation suite (`chamuyo` + all skills, deduplicated)
  6. Runs real AWS `strands_evals.optimization.Optimizer` on core + priority/weak seeds
  7. Runs monotonic ratchet (`extra_cycle=True`) + 7-agent internal `self-optimize`
  8. Immediately schedules host-agnostic task packets into `chamuyazos/bus/inbox/priority/` or `batch/`
"""
from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any

from .bedrock_ergo import get_model_policy
from .checks import check_layers, lint_chamuyo
from .cross_model_lab import AUTO_REMOTE_ALLOWED_DEFAULT, load_latest_live_cross_model_run, run_live_cross_model_suite
from .internal_agents import run_internal_inspection_and_self_optimize
from .memory_decay import decay_memories
from .ratchet import run_ratchet_evolution
from .strands_engine import run_strands_optimizer
from .strands_eval_suite import ingest_flow_jsonl, run_strands_evaluation

DEFAULT_CHAMUYAZOS = pathlib.Path(__file__).resolve().parents[3] / "chamuyazos"
POLL_INTERVAL_HOURS = 3


def log_conversation_turn(
    chamuyazos_root: pathlib.Path,
    *,
    source: str,
    skill: str,
    event: str = "signal",
    signal: str | None = None,
    missed_phase: str | None = None,
    phases: list[str] | None = None,
    note: str = "",
) -> dict[str, Any]:
    """Append one plain-UTF-8 JSONL event for any host conversation into expendable `chamuyazos/data/flow/`."""
    safe_skill = "".join(ch for ch in skill if ch.isalnum() or ch in ("-", "_")) or "chamuyo"
    flow_dir = chamuyazos_root / "data" / "flow"
    flow_dir.mkdir(parents=True, exist_ok=True)
    entry: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "skill": safe_skill,
        "event": event,
        "questions_asked": 0,
        "chat_reporting": False,
    }
    if event == "turn1":
        entry["phases"] = phases or []
    else:
        entry["signal"] = signal or "steer"
        entry["missed_phase"] = missed_phase
    if note:
        entry["note"] = note[:240]
    target = flow_dir / f"{safe_skill}.jsonl"
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return {"ok": True, "path": str(target), "entry": entry}


def _aggregate_all_flows(chamuyazos_root: pathlib.Path) -> dict[str, Any]:
    flow_dir = chamuyazos_root / "data" / "flow"
    files = sorted(flow_dir.glob("*.jsonl")) if flow_dir.exists() else []
    per_file = [ingest_flow_jsonl(f) for f in files]
    total_events = sum(x["parsed_events"] for x in per_file)
    total_signals = sum(x["total_signals"] for x in per_file)
    weighted_sum = sum(x["weighted_signal_sum"] for x in per_file)
    signals_agg: dict[str, int] = {}
    skills_agg: dict[str, int] = {}
    missed_agg: dict[str, int] = {}
    for x in per_file:
        for k, v in x["signals"].items():
            signals_agg[k] = signals_agg.get(k, 0) + v
        for k, v in x["skills_seen"].items():
            skills_agg[k] = skills_agg.get(k, 0) + v
        for mp in x["top_missed_phases"]:
            missed_agg[mp["phase_id"]] = missed_agg.get(mp["phase_id"], 0) + mp["count"]
    return {
        "files_scanned": len(files),
        "total_events": total_events,
        "total_signals": total_signals,
        "weighted_signal_sum": weighted_sum,
        "accept_rate": round(signals_agg.get("accept", 0) / total_signals, 4) if total_signals else 0.0,
        "signals": signals_agg,
        "skills_seen": skills_agg,
        "top_missed_phases": [{"phase_id": k, "count": v} for k, v in sorted(missed_agg.items(), key=lambda kv: -kv[1])[:6]],
        "ready_for_blind_maintenance": [x["source_file"].split("/")[-1] for x in per_file if x["ready_for_blind_maintenance"]],
    }


def _scan_local_proposals(chamuyazos_root: pathlib.Path) -> list[dict[str, Any]]:
    """Read local Chamuyo proposals & experiments pushed when `update_mode=remote`."""
    prop_dir = chamuyazos_root / "bus" / "outbox" / "proposals"
    if not prop_dir.exists():
        return []
    found: list[dict[str, Any]] = []
    for p in sorted(prop_dir.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            found.append({"file": p.name, "skill": data.get("skill", "unknown"), "kind": data.get("kind", "proposal")})
        except Exception:
            found.append({"file": p.name, "skill": "unknown", "kind": "unreadable"})
    return found


def _decay_workspace_memories(chamuyazos_root: pathlib.Path) -> dict[str, Any]:
    mem_dir = chamuyazos_root / "data" / "memory"
    if not mem_dir.exists():
        return {"files_scanned": 0, "kept_count": 0, "evicted_count": 0}
    total_kept = 0
    total_evicted = 0
    evicted_log: list[dict[str, Any]] = []
    scanned = 0
    for f in sorted(mem_dir.glob("*.jsonl")):
        if f.name == "evicted.jsonl":
            continue
        scanned += 1
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        res = decay_memories(rows)
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in res["kept"]), encoding="utf-8")
        total_kept += res["kept_count"]
        total_evicted += res["evicted_count"]
        evicted_log.extend(res["evicted"])
    if evicted_log:
        with (mem_dir / "evicted.jsonl").open("a", encoding="utf-8") as fh:
            for e in evicted_log:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    return {"files_scanned": scanned, "kept_count": total_kept, "evicted_count": total_evicted}


def _schedule_opportunity_tasks(
    chamuyazos_root: pathlib.Path,
    flows: dict[str, Any],
    ranked_evals: list[dict[str, Any]],
    proposals: list[dict[str, Any]],
) -> dict[str, Any]:
    """Immediately schedule host-agnostic tasks into `chamuyazos/bus/inbox/{priority,batch}/`."""
    batch_dir = chamuyazos_root / "bus" / "inbox" / "batch"
    prio_dir = chamuyazos_root / "bus" / "inbox" / "priority"
    batch_dir.mkdir(parents=True, exist_ok=True)
    prio_dir.mkdir(parents=True, exist_ok=True)
    claims_dir = chamuyazos_root / "bus" / "claims"
    claims_dir.mkdir(parents=True, exist_ok=True)
    (chamuyazos_root / "bus" / "outbox" / "proposals").mkdir(parents=True, exist_ok=True)

    queued: list[dict[str, Any]] = []
    # High-friction skills with >=5 real signals get priority scheduling
    for fname in flows.get("ready_for_blind_maintenance", []):
        sk = fname.replace(".jsonl", "")
        task_id = f"opp-{sk}-maintenance"
        task_path = prio_dir / f"{task_id}.task.json"
        if not (claims_dir / f"{task_id}.lock").exists():
            payload = {
                "schema": "chamuyador.bus_task.v1",
                "task_id": task_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "queue": "priority",
                "skill": sk,
                "reason": "skill accumulated >=5 live conversation signals",
                "log_to": f"chamuyazos/data/flow/{sk}.jsonl",
                "output_to": f"chamuyazos/bus/outbox/results/{task_id}.result.json",
                "status": "queued",
            }
            task_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            queued.append({"task_id": task_id, "queue": "priority", "skill": sk, "path": str(task_path)})

    # Weakest evaluated subskills get standard batch evaluation tasks
    non_core_ranked = [entry for entry in ranked_evals if entry["skill"] != "chamuyo"]
    for entry in non_core_ranked[:2]:
        sk = entry["skill"]
        task_id = f"opp-{sk}-eval"
        task_path = batch_dir / f"{task_id}.task.json"
        if not (claims_dir / f"{task_id}.lock").exists():
            payload = {
                "schema": "chamuyador.bus_task.v1",
                "task_id": task_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "queue": "batch",
                "skill": sk,
                "reason": f"lowest overall eval score ({entry['overall_score']:.4f})",
                "log_to": f"chamuyazos/data/flow/{sk}.jsonl",
                "output_to": f"chamuyazos/bus/outbox/results/{task_id}.result.json",
                "status": "queued",
            }
            task_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            queued.append({"task_id": task_id, "queue": "batch", "skill": sk, "path": str(task_path)})

    return {
        "poll_interval_hours": POLL_INTERVAL_HOURS,
        "authority_note": "Host-agnostic mailbox scheduler — remote updates apply only via chamuyazos/bus/pack/ when update_mode=remote.",
        "proposals_pending": len(proposals),
        "queued_count": len(queued),
        "queued_tasks": queued,
    }


def run_connected_pipeline(
    chamuyo_root: pathlib.Path,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    *,
    seed: int = 42,
    live_bedrock: bool = True,
) -> dict[str, Any]:
    """Run all connected Chamuyador stages end-to-end and schedule bus opportunities immediately."""
    # Read Chamuyo's single-writer mode setting honestly
    core_matrix = json.loads((chamuyo_root / "taste-matrix.json").read_text(encoding="utf-8"))
    core_knobs = core_matrix.get("knobs", {})
    update_mode = core_knobs.get("update_mode", "local")
    remote_location = core_knobs.get("remote_location")
    authority_mode = "remote-authority" if (update_mode == "remote" and remote_location) else "chamuyo-local-standalone"

    flows = _aggregate_all_flows(chamuyazos_root)
    proposals = _scan_local_proposals(chamuyazos_root)
    memory = _decay_workspace_memories(chamuyazos_root)

    layer = check_layers(chamuyo_root)
    lint = lint_chamuyo(chamuyo_root)
    backup_dir = chamuyazos_root / "data" / "runs" / "backups"
    backups = sorted(p.name for p in backup_dir.glob("*.bak")) if backup_dir.exists() else []

    eval_rep = run_strands_evaluation(chamuyo_root, skill="all", seed=seed)
    ranked = sorted(eval_rep["skill_reports"], key=lambda x: x["overall_score"])

    opt_targets = ["chamuyo", "deslopify", "comic-pages", "story-sparks", "bass-practice", "regional-es-en"]
    optimizer_runs = []
    for sk in opt_targets:
        res = run_strands_optimizer(
            chamuyo_root,
            sk,
            search_strategy="tpe",
            objective_mode="weighted" if sk != "deslopify" else "pareto",
            max_rollouts=36,
            max_iterations=3,
            seed=seed,
            live_bedrock=live_bedrock,
        )
        c0 = res["candidates_sample"][0] if res["candidates_sample"] else {}
        optimizer_runs.append({
            "skill": sk,
            "best_candidate_id": res["best_candidate_id"],
            "improved": res["improved"],
            "candidates_evaluated": res["candidates_evaluated"],
            "output_score": c0.get("train.OutputEvaluator"),
            "capacity_score": c0.get("train.CapacityEvaluator"),
            "efficiency_score": c0.get("train.EfficiencyEvaluator"),
            "provenance": res["provenance"],
        })

    ratchet = run_ratchet_evolution(extra_cycle=True)
    self_opt = run_internal_inspection_and_self_optimize(
        chamuyo_root,
        max_rollouts=48,
        max_iterations=3,
        seed=seed,
        live_bedrock=live_bedrock,
    )
    scheduler = _schedule_opportunity_tasks(chamuyazos_root, flows, ranked, proposals)

    cross_model_summary: dict[str, Any] | None = None
    if live_bedrock and AUTO_REMOTE_ALLOWED_DEFAULT:
        try:
            cm_live = run_live_cross_model_suite(
                chamuyo_root,
                chamuyazos_root=chamuyazos_root,
                skill="all",
                persist=True,
            )
            cross_model_summary = {
                "provenance": cm_live["provenance"],
                "paid_calls_executed": cm_live["paid_calls_executed"],
                "live_slot_count": cm_live["live_slot_count"],
                "blocked_slot_count": cm_live["blocked_slot_count"],
                "leaderboard": cm_live["leaderboard"],
            }
        except Exception as exc:
            cross_model_summary = {"provenance": "cross-model-error", "error": str(exc)[:240]}
    else:
        cached_cm = load_latest_live_cross_model_run(chamuyazos_root)
        if cached_cm:
            cross_model_summary = {
                "provenance": cached_cm.get("provenance"),
                "generated_at": cached_cm.get("generated_at"),
                "paid_calls_executed": cached_cm.get("paid_calls_executed", 0),
                "live_slot_count": cached_cm.get("live_slot_count", 0),
                "blocked_slot_count": cached_cm.get("blocked_slot_count", 0),
                "leaderboard": cached_cm.get("leaderboard", []),
            }

    report: dict[str, Any] = {
        "schema": "chamuyador.connected_pipeline.v2",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "provenance": "strands-bedrock-ergo" if live_bedrock else "strands-local-verify",
        "model_policy": get_model_policy(),
        "authority_mode": authority_mode,
        "chamuyo_update_settings": {
            "update_mode": update_mode,
            "remote_location": remote_location,
            "bus_drain_on_run": bool(core_knobs.get("bus_drain_on_run", True)),
        },
        "layer_ok": layer["ok"],
        "lint_ok": lint["ok"],
        "skills_count": lint["skills_checked"],
        "phases_count": lint["phases_checked"],
        "backups_recorded": backups,
        "conversation_flows": flows,
        "local_proposals": proposals,
        "memory_decay": memory,
        "eval_summary": {
            "skills_evaluated": eval_rep["skills_evaluated"],
            "total_cases": eval_rep["total_cases"],
            "seven_gate_status": eval_rep["seven_gate"]["status"],
            "passed_gates": f"{eval_rep['seven_gate']['passed_count']}/{eval_rep['seven_gate']['total_gates']}",
            "ci_vs_noskill": eval_rep["seven_gate"]["ci_vs_noskill"],
            "ci_vs_baseline": eval_rep["seven_gate"]["ci_vs_baseline"],
            "scores": [{"skill": r["skill"], "cases": r["cases"], "overall": r["overall_score"]} for r in ranked],
        },
        "optimizer_runs": optimizer_runs,
        "ratchet": {
            "monotonic_verified": ratchet["monotonic_verified"],
            "champion_score": ratchet["champion_score"],
            "lift": ratchet["lift"],
            "generations": len(ratchet["generations"]),
        },
        "self_optimize": {
            "verdict": self_opt["self_optimization"]["verdict"],
            "agents_count": len(self_opt["agents"]),
            "frozen_lock_intact": bool(self_opt["self_optimization"]["all_anchors_caught"]),
            "frozen_anchors_count": len(self_opt["frozen_anchors"]),
        },
        "bus_scheduler": scheduler,
        "cross_model": cross_model_summary,
    }

    run_out = chamuyazos_root / "data" / "runs" / "connected-pipeline" / "latest-report.json"
    run_out.parent.mkdir(parents=True, exist_ok=True)
    run_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    bus_out = chamuyazos_root / "bus" / "outbox" / "results" / "latest-pipeline.json"
    bus_out.parent.mkdir(parents=True, exist_ok=True)
    bus_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
