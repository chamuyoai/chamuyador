"""Unified CLI for chamuyador-runner."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from .baseline_and_usage_engine import build_pasteable_model_prompts, run_baseline_and_usage_radar
from .bedrock_ergo import DEFAULT_BEDROCK_REGION, DEFAULT_ERGO_MODEL_ID, get_model_policy, run_ergo_smoke_check
from .research_permutation_lab import run_deep_research_permutation_profile
from .checks import check_layers, lint_chamuyo, pack_skills
from .command_registry import COMMAND_REGISTRY, render_commands_markdown
from .detached import create_detached_spec, run_detached_spec
from .drift_watch import detect_capability_absorption
from .ergo_analysis import run_ergo_analysis
from .evolution_loop import evolve_all_subskills, evolve_subskill
from .internal_agents import run_internal_inspection_and_self_optimize
from .memory_decay import decay_memories
from .ratchet import run_ratchet_evolution
from .routing_lab import run_routing_lab
from .eval_scoring import run_scoring_lab
from .cross_model_lab import run_cross_model_lab
from .ecosystem_review import run_ecosystem_review
from .snapshot_builder import build_snapshot
from .pipeline import DEFAULT_CHAMUYAZOS, log_conversation_turn, run_connected_pipeline
from .possibility_factory import (
    HARD_ITERATION_CAP,
    run_failure_triggered_optimization,
    run_possibility_factory_all,
    run_possibility_factory_genesis,
)
from .prompt_hierarchy import formulate_idea, render_hierarchy_markdown, run_prompt_hierarchy_cycle
from .strands_engine import run_strands_optimizer
from .strands_eval_suite import ingest_flow_jsonl, run_strands_evaluation
from .validation_lab import run_validation_lab
from .vault_sync import apply_sync_head, export_sync_head
from .velocity_and_variants import build_velocity_report

DEFAULT_CHAMUYO = pathlib.Path(__file__).resolve().parents[3] / "chamuyo"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="chamuyador", description="Chamuyador Python Runner (AWS Strands Optimizer + Detached Engine)")
    parser.add_argument("--chamuyo-root", type=pathlib.Path, default=DEFAULT_CHAMUYO)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check-layers")
    sub.add_parser("lint")
    sub.add_parser("ergo-status")

    p_pack = sub.add_parser("pack")
    p_pack.add_argument("--out", type=pathlib.Path, required=True)
    p_pack.add_argument("--no-zip", action="store_true")

    p_oss = sub.add_parser("export-oss")
    p_oss.add_argument("--out", type=pathlib.Path, required=True)
    p_oss.add_argument("--zip", type=pathlib.Path, default=None)

    p_thin = sub.add_parser("build-thin-shell")
    p_thin.add_argument("--out", type=pathlib.Path, required=True)
    p_thin.add_argument("--zip", type=pathlib.Path, default=None)

    p_rat = sub.add_parser("ratchet")
    p_rat.add_argument("--next", action="store_true")

    sub.add_parser("validate-lab")

    p_opt = sub.add_parser("strands-optimize")
    p_opt.add_argument("--skill", default="comic-pages")
    p_opt.add_argument("--search", choices=["tpe", "thompson"], default="tpe")
    p_opt.add_argument("--objective", choices=["weighted", "pareto", "efficiency"], default="weighted")
    p_opt.add_argument("--rollouts", type=int, default=48)
    p_opt.add_argument("--iterations", type=int, default=4)
    p_opt.add_argument("--seed", type=int, default=42)
    p_opt.add_argument("--offline-ci", action="store_true", help="Run zero-Bedrock deterministic Strands verification")

    p_evo = sub.add_parser("evolve")
    p_evo.add_argument("--skill", default="all", help="Subskill name or 'all'")
    p_evo.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_evo.add_argument("--apply", action="store_true", help="Apply winning Strands mutations with .bak backup & automatic rollback guard")
    p_evo.add_argument("--offline-ci", action="store_true", help="Use deterministic Strands LearningsProposer instead of live Bedrock Reflection")
    p_evo.add_argument("--seed", type=int, default=42)
    p_evo.add_argument("--out", type=pathlib.Path, default=None)

    p_mk = sub.add_parser("create-spec")
    p_mk.add_argument("--skill", default="comic-pages")
    p_mk.add_argument("--runtime", default="bedrock-ergo-us-east-1")
    p_mk.add_argument("--model-id", default=DEFAULT_ERGO_MODEL_ID)
    p_mk.add_argument("--region", default=DEFAULT_BEDROCK_REGION)
    p_mk.add_argument("--live-bedrock", action="store_true")
    p_mk.add_argument("--search", choices=["tpe", "thompson"], default="tpe")
    p_mk.add_argument("--objective", choices=["weighted", "pareto", "efficiency"], default="weighted")
    p_mk.add_argument("--rollouts", type=int, default=24)
    p_mk.add_argument("--out", type=pathlib.Path, required=True)

    p_run = sub.add_parser("run-detached")
    p_run.add_argument("spec_file", type=pathlib.Path)
    p_run.add_argument("--out-dir", type=pathlib.Path, default=pathlib.Path("runs"))

    p_snap = sub.add_parser("export-snapshot")
    p_snap.add_argument("--out", type=pathlib.Path, required=True)
    p_snap.add_argument("--packed-dir", type=pathlib.Path, default=None)

    p_dec = sub.add_parser("decay")
    p_dec.add_argument("memory_file", type=pathlib.Path)

    p_br = sub.add_parser("serve-bridge")
    p_br.add_argument("--host", default="127.0.0.1")
    p_br.add_argument("--port", type=int, default=8787)

    p_self = sub.add_parser("self-optimize")
    p_self.add_argument("--rollouts", type=int, default=48)
    p_self.add_argument("--iterations", type=int, default=3)
    p_self.add_argument("--seed", type=int, default=7)
    p_self.add_argument("--live-bedrock", action="store_true")
    p_self.add_argument("--model-id", default=DEFAULT_ERGO_MODEL_ID)
    p_self.add_argument("--region", default=DEFAULT_BEDROCK_REGION)

    p_es = sub.add_parser("export-sync-head")
    p_es.add_argument("--out", type=pathlib.Path, required=True)

    p_as = sub.add_parser("apply-sync-head")
    p_as.add_argument("bundle_file", type=pathlib.Path)
    p_as.add_argument("--target", type=pathlib.Path, required=True)

    p_ev = sub.add_parser("eval-suite")
    p_ev.add_argument("--skill", default="all", help="Skill name, 'chamuyo', or 'all'")
    p_ev.add_argument("--flow", type=pathlib.Path, default=None, help="Optional chamuyazos/data/flow/*.jsonl trace")
    p_ev.add_argument("--seed", type=int, default=42)
    p_ev.add_argument("--out", type=pathlib.Path, default=None)

    p_if = sub.add_parser("ingest-flow")
    p_if.add_argument("flow_file", type=pathlib.Path)
    p_if.add_argument("--out", type=pathlib.Path, default=None)

    p_lt = sub.add_parser("log-turn")
    p_lt.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_lt.add_argument("--source", default="local-agent")
    p_lt.add_argument("--skill", required=True)
    p_lt.add_argument("--event", choices=["turn1", "signal"], default="signal")
    p_lt.add_argument("--signal", choices=["accept", "steer", "regen", "abandon"], default=None)
    p_lt.add_argument("--missed-phase", default=None)
    p_lt.add_argument("--note", default="")

    p_rp = sub.add_parser("run-pipeline")
    p_rp.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_rp.add_argument("--seed", type=int, default=42)
    p_rp.add_argument("--offline-ci", action="store_true", help="Run deterministic Strands verification without live Bedrock calls")
    p_rp.add_argument("--out", type=pathlib.Path, default=None)

    p_cmd = sub.add_parser("commands")
    p_cmd.add_argument("--markdown", action="store_true")
    p_cmd.add_argument("--out", type=pathlib.Path, default=None)

    p_an = sub.add_parser("analyze")
    p_an.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_an.add_argument("--live-bedrock", action="store_true")
    p_an.add_argument("--model-id", default=DEFAULT_ERGO_MODEL_ID)
    p_an.add_argument("--region", default=DEFAULT_BEDROCK_REGION)
    p_an.add_argument("--max-tokens", type=int, default=1024)
    p_an.add_argument("--out", type=pathlib.Path, default=None)

    p_op = sub.add_parser("opportunities")
    p_op.add_argument("--out", type=pathlib.Path, default=None)

    p_rl = sub.add_parser("routing-lab")
    p_rl.add_argument("--out", type=pathlib.Path, default=None)

    p_sl = sub.add_parser("scoring-lab")
    p_sl.add_argument("--out", type=pathlib.Path, default=None)

    p_cm = sub.add_parser("cross-model-lab")
    p_cm.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_cm.add_argument("--skill", default="all", help="Subskill name or 'all'")
    p_cm.add_argument("--region", default=DEFAULT_BEDROCK_REGION)
    p_cm.add_argument("--max-tokens", type=int, default=1400)
    p_cm.add_argument("--prompt", default=None, help="Optional custom prompt override")
    p_cm.add_argument("--offline", action="store_true", help="Skip live remote calls and emit catalog + latest saved run")
    p_cm.add_argument("--out", type=pathlib.Path, default=None)

    p_er = sub.add_parser("ecosystem-review")
    p_er.add_argument("--out", type=pathlib.Path, default=None)

    p_ia = sub.add_parser("idea-add")
    p_ia.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_ia.add_argument("--id", required=True)
    p_ia.add_argument("--skill", required=True)
    p_ia.add_argument("--phase", default="idea-micro-probe")
    p_ia.add_argument("--hypothesis", required=True)
    p_ia.add_argument("--failure-mode", required=True)
    p_ia.add_argument("--counter-balance", required=True)
    p_ia.add_argument("--probe", action="append", required=True, help="Repeat --probe for each cheap T1 micro-probe")

    p_ph = sub.add_parser("probe-hierarchy")
    p_ph.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_ph.add_argument("--idea", default=None, help="Optional single idea_id; omit to probe entire Idea Library")
    p_ph.add_argument("--repeats", type=int, default=5)
    p_ph.add_argument("--escalate-t2", action="store_true", help="Automatically escalate T1 graduates into T2 Strands Optimizer")
    p_ph.add_argument("--seed", type=int, default=42)
    p_ph.add_argument("--markdown", action="store_true", help="Render PROMPT-TESTING-HIERARCHY.md documentation")
    p_ph.add_argument("--out", type=pathlib.Path, default=None)

    p_pf = sub.add_parser("possibility-factory")
    p_pf.add_argument("--skill", default="all", help="Subskill name or 'all'")
    p_pf.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_pf.add_argument("--out", type=pathlib.Path, default=None)

    p_eo = sub.add_parser("eval-or-optimize")
    p_eo.add_argument("--skill", required=True, help="Subskill name to score first and optimize ONLY on failure")
    p_eo.add_argument("--input-file", type=pathlib.Path, required=True, help="Path to text-heavy Turn-1 output to score")
    p_eo.add_argument("--repair-file", type=pathlib.Path, action="append", default=[], help="Optional repair text files (repeatable, <=5)")
    p_eo.add_argument("--mode", choices=["standard", "maintenance", "interpretation"], default="standard")
    p_eo.add_argument("--max-iterations", type=int, default=HARD_ITERATION_CAP)
    p_eo.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_eo.add_argument("--out", type=pathlib.Path, default=None)

    p_br = sub.add_parser("baseline-radar")
    p_br.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_br.add_argument("--out", type=pathlib.Path, default=None)

    p_rp = sub.add_parser("research-profile")
    p_rp.add_argument("--connection", default="story-sparks -> short-story-craft / comic-pages")
    p_rp.add_argument("--chamuyazos-root", type=pathlib.Path, default=DEFAULT_CHAMUYAZOS)
    p_rp.add_argument("--out", type=pathlib.Path, default=None)

    p_es = sub.add_parser("ergo-smoke")
    p_es.add_argument("--model-id", default=DEFAULT_ERGO_MODEL_ID)
    p_es.add_argument("--region", default=DEFAULT_BEDROCK_REGION)
    p_es.add_argument("--prompt", default="Reply with exactly: ERGO_OK")

    p_mp = sub.add_parser("model-prompt")
    p_mp.add_argument("--model", default="<MODEL_NAME>", help="Target model name (e.g. 'DeepSeek R1', 'Grok 3', 'Muse Spark')")
    p_mp.add_argument(
        "--mode",
        choices=["full-21-probe-baseline", "quick-5-probe-smoke", "possibility-crucible-3", "chisme-collaborator-run", "all"],
        default="quick-5-probe-smoke",
    )

    args = parser.parse_args(argv)

    if args.cmd == "check-layers":
        res = check_layers(args.chamuyo_root)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "lint":
        res = lint_chamuyo(args.chamuyo_root)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "ergo-status":
        print(json.dumps(get_model_policy(), indent=2))
        return 0
    if args.cmd == "pack":
        res = pack_skills(args.chamuyo_root, args.out, make_zip=not args.no_zip)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd in ("export-oss", "build-thin-shell"):
        import importlib.util
        prev_bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec = importlib.util.spec_from_file_location("chamuyo_local_check", args.chamuyo_root / "scripts" / "local_check.py")
            assert spec and spec.loader
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            fn = mod.export_oss_edition if args.cmd == "export-oss" else mod.build_thin_shell
            res = fn(args.chamuyo_root, args.out, zip_path=args.zip)
        finally:
            sys.dont_write_bytecode = prev_bytecode
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "ratchet":
        print(json.dumps(run_ratchet_evolution(extra_cycle=args.next), indent=2))
        return 0
    if args.cmd == "validate-lab":
        print(json.dumps(run_validation_lab(args.chamuyo_root), indent=2))
        return 0
    if args.cmd == "strands-optimize":
        res = run_strands_optimizer(
            args.chamuyo_root,
            args.skill,
            search_strategy=args.search,
            objective_mode=args.objective,
            max_rollouts=args.rollouts,
            max_iterations=args.iterations,
            seed=args.seed,
            live_bedrock=not args.offline_ci,
        )
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "evolve":
        if args.skill == "all":
            rep = evolve_all_subskills(
                args.chamuyo_root,
                chamuyazos_root=args.chamuyazos_root,
                apply=args.apply,
                live_bedrock=not args.offline_ci,
                seed=args.seed,
            )
        else:
            rep = evolve_subskill(
                args.chamuyo_root,
                args.skill,
                chamuyazos_root=args.chamuyazos_root,
                apply=args.apply,
                live_bedrock=not args.offline_ci,
                seed=args.seed,
            )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "create-spec":
        spec = create_detached_spec(
            skill=args.skill,
            target_runtime=args.runtime,
            model_id=args.model_id,
            region=args.region,
            live_bedrock=args.live_bedrock,
            search_strategy=args.search,
            objective_mode=args.objective,
            max_rollouts=args.rollouts,
        )
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(spec, indent=2))
        return 0
    if args.cmd == "run-detached":
        spec = json.loads(args.spec_file.read_text(encoding="utf-8"))
        bundle = run_detached_spec(args.chamuyo_root, spec, out_dir=args.out_dir)
        print(json.dumps(bundle, indent=2))
        return 0
    if args.cmd == "export-snapshot":
        snap = build_snapshot(args.chamuyo_root, args.out, packed_dir=args.packed_dir)
        print(json.dumps({"ok": True, "out": str(args.out), "skills": len(snap["catalog"]["skills"]), "strands_runs": len(snap["strands_runs"]), "lint_ok": snap["lint"]["ok"]}, indent=2))
        return 0
    if args.cmd == "decay":
        entries = [json.loads(ln) for ln in args.memory_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        print(json.dumps(decay_memories(entries), indent=2))
        return 0
    if args.cmd == "export-sync-head":
        b = export_sync_head(args.chamuyo_root)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": True, "head_sha": b["head_sha"], "skills": len(b["skills"]), "phases": len(b["phases"]), "assets": len(b["assets"])}, indent=2))
        return 0
    if args.cmd == "apply-sync-head":
        b = json.loads(args.bundle_file.read_text(encoding="utf-8"))
        res = apply_sync_head(b, args.target)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "eval-suite":
        rep = run_strands_evaluation(args.chamuyo_root, skill=args.skill, flow_jsonl=args.flow, seed=args.seed)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0 if rep["lint_ok"] and rep["layer_ok"] else 1
    if args.cmd == "ingest-flow":
        res = ingest_flow_jsonl(args.flow_file)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "log-turn":
        res = log_conversation_turn(
            args.chamuyazos_root,
            source=args.source,
            skill=args.skill,
            event=args.event,
            signal=args.signal,
            missed_phase=args.missed_phase,
            note=args.note,
        )
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "run-pipeline":
        rep = run_connected_pipeline(args.chamuyo_root, args.chamuyazos_root, seed=args.seed, live_bedrock=not args.offline_ci)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0 if rep["lint_ok"] and rep["layer_ok"] else 1
    if args.cmd == "commands":
        rendered = render_commands_markdown() if args.markdown else json.dumps(list(COMMAND_REGISTRY), indent=2) + "\n"
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        return 0
    if args.cmd == "analyze":
        res = run_ergo_analysis(
            args.chamuyazos_root,
            live_bedrock=args.live_bedrock,
            model_id=args.model_id,
            region_name=args.region,
            max_tokens=args.max_tokens,
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=2))
        return 0 if res["status"] in ("executed", "offline_no_ai") else 1
    if args.cmd == "opportunities":
        rep = build_velocity_report(args.chamuyo_root)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "routing-lab":
        rep = run_routing_lab(args.chamuyo_root)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "scoring-lab":
        rep = run_scoring_lab()
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "cross-model-lab":
        rep = run_cross_model_lab(
            args.chamuyo_root,
            execute_live=not args.offline,
            chamuyazos_root=args.chamuyazos_root,
            skill=args.skill,
            region=args.region,
            max_tokens=args.max_tokens,
            custom_prompt=args.prompt,
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "ecosystem-review":
        rep = run_ecosystem_review(args.chamuyo_root)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "idea-add":
        entry = formulate_idea(
            args.chamuyazos_root,
            idea_id=args.id,
            target_skill=args.skill,
            phase_candidate=args.phase,
            hypothesis=args.hypothesis,
            failure_mode_prevented=args.failure_mode,
            counter_balance=args.counter_balance,
            micro_probes=args.probe,
        )
        print(json.dumps(entry, indent=2))
        return 0
    if args.cmd == "probe-hierarchy":
        if args.markdown:
            rendered = render_hierarchy_markdown()
            if args.out is not None:
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_text(rendered, encoding="utf-8")
            print(rendered, end="")
            return 0
        rep = run_prompt_hierarchy_cycle(
            args.chamuyo_root,
            args.chamuyazos_root,
            idea_id=args.idea,
            repeats=args.repeats,
            escalate_t2=args.escalate_t2,
            seed=args.seed,
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "self-optimize":
        print(json.dumps(run_internal_inspection_and_self_optimize(args.chamuyo_root, max_rollouts=args.rollouts, max_iterations=args.iterations, seed=args.seed, live_bedrock=args.live_bedrock, model_id=args.model_id, region_name=args.region), indent=2))
        return 0
    if args.cmd == "serve-bridge":
        import uvicorn
        from .bridge_server import create_app
        uvicorn.run(create_app(), host=args.host, port=args.port)
        return 0
    if args.cmd == "possibility-factory":
        if args.skill == "all":
            rep = run_possibility_factory_all(args.chamuyo_root, chamuyazos_root=args.chamuyazos_root, persist=True)
        else:
            rep = run_possibility_factory_genesis(args.chamuyo_root, args.skill)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "eval-or-optimize":
        init_text = args.input_file.read_text(encoding="utf-8")
        repairs = [p.read_text(encoding="utf-8") for p in args.repair_file]
        rep = run_failure_triggered_optimization(
            args.chamuyo_root,
            args.skill,
            init_text,
            repair_text_outputs=repairs,
            chamuyazos_root=args.chamuyazos_root,
            mode=args.mode,
            max_iterations=args.max_iterations,
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0 if rep["final_eval"]["passed"] else 1
    if args.cmd == "baseline-radar":
        rep = run_baseline_and_usage_radar(args.chamuyo_root, args.chamuyazos_root, persist=True)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "research-profile":
        rep = run_deep_research_permutation_profile(
            domain_or_connection=args.connection,
            chamuyazos_root=args.chamuyazos_root,
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(rep, indent=2))
        return 0
    if args.cmd == "ergo-smoke":
        res = run_ergo_smoke_check(model_id=args.model_id, region_name=args.region, prompt=args.prompt)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "model-prompt":
        kits = build_pasteable_model_prompts(args.model)
        if args.mode == "all":
            print(json.dumps(kits, indent=2))
        else:
            picked = next(k for k in kits if k["id"] == args.mode)
            print(picked["prompt"])
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
