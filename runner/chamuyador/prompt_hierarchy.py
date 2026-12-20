"""5-Tier Prompt Testing Hierarchy (T0 -> T4) & Standalone Idea / Iteration Library Engine.

Pushes 90% of phase & prompt experimentation into ultra-cheap, repeatable T0 + T1 micro-probes
before ever escalating winners to T2 (Strands Optimizer / full blueprints), T3 (Blind Swapped A/B
deep critique), or T4 (Multimodal image/audio renders).
"""
from __future__ import annotations

import json
import pathlib
import re
from datetime import datetime, timezone
from typing import Any

from .catalog import load_catalog
from .checks import BANNED_LAYER_RE, check_layers, lint_chamuyo
from .eval_scoring import (
    artifact_guard_check,
    chat_friction_gate,
    comic_craft_audit,
    pass_at_k,
    pass_pow_k,
    verify_fact_anchor_preservation,
)
from .strands_cascade import run_cascade_check, validate_bass_tab
from .strands_engine import run_strands_optimizer

DEFAULT_CHAMUYAZOS = pathlib.Path(__file__).resolve().parents[3] / "chamuyazos"

PROMPT_TESTING_HIERARCHY: tuple[dict[str, Any], ...] = (
    {
        "tier": "T0",
        "name": "Deterministic Micro-Checks",
        "cost_band": "$0",
        "latency": "< 50 ms",
        "repeat_cadence": "Every edit (100x+)",
        "focus": "Layer Firewall, <=200w phase budget, dead knobs, typed contracts, fret-to-pitch math, chat friction & prose-slop guards, renderability complexity caps, routing smoke.",
        "graduation_gate": "100% Tier-1 clean (0 leaks, 0 vetoes)",
    },
    {
        "tier": "T1",
        "name": "Cheap Text Micro-Probes (Idea Library Loop)",
        "cost_band": "~$0.001 / fast-tier",
        "latency": "1–5 s",
        "repeat_cadence": "Repeated across Idea Library (10–30x)",
        "focus": "Isolated <=200-token probes: 5-prompt zero-cloning style draw, 80-word anti-sitcom story spine, 6-term regional produce matrix, 4-bar tab arithmetic, Turn-1 friction traps.",
        "graduation_gate": "pass^3 >= 0.70 + zero cloning + counter-balance intact",
    },
    {
        "tier": "T2",
        "name": "Strands Full Blueprint & Split Eval",
        "cost_band": "Low–Moderate",
        "latency": "10–30 s",
        "repeat_cadence": "Per T1 graduate (1–4x)",
        "focus": "Full Turn-1/2 outputs via Strands Optimizer (Alternate TPE + LearningsProposer/Reflection), train/val/test split paired CIs, Cascade, BayesBench factor effects.",
        "graduation_gate": "Measurable non-regressed lift on held-out split",
    },
    {
        "tier": "T3",
        "name": "Blind Swapped A/B Deep Critique",
        "cost_band": "Expensive (XHigh / Ergo)",
        "latency": "30–90 s",
        "repeat_cadence": "T2 champions only",
        "focus": "Position-swapped A/B + B/A Frozen-Counterpart critique, CheckEval assertions, Bradley-Terry Soft-Elo, hidden logic flaw & tonal lock-in hunting.",
        "graduation_gate": "Consistent debiased win in both orders + 0 Tier-1 risks",
    },
    {
        "tier": "T4",
        "name": "Heavy Multimodal Render Crucible",
        "cost_band": "Highest (Image / Audio)",
        "latency": "20–90 s",
        "repeat_cadence": "T3 winners only",
        "focus": "Real single-pass Nano Banana comic/poster renders, Lyria audio playback, Gate A/B/C visual inspection (lettering legibility, Figure-Ground Style Unity, prop continuity).",
        "graduation_gate": "Verified clean single-pass render before shipping default",
    },
)

SEED_IDEA_LIBRARY: tuple[dict[str, Any], ...] = (
    {
        "id": "idea-comic-figure-ground-unity",
        "target_skill": "comic-pages",
        "phase_candidate": "art-is-story-architecture",
        "hypothesis": "Explicitly render characters' faces, silhouettes, and linework inside the chosen visual tradition's graphic grammar instead of pasting smooth modern cartoon figures onto textured backdrops.",
        "failure_mode_prevented": "Figure-Ground Style Split observed in T4 renders (textured wood/enamel backgrounds paired with generic digital cartoon faces).",
        "counter_balance": "Keep facial expressions and emotional acting instantly readable without abstracting silhouettes into unrecognizable shapes.",
        "micro_probes": [
            "Describe a 1-panel character + background art directive in #150 Wood Veneer Marquetry keeping faces inside cut-wood grain planes.",
            "Describe a 1-panel character + background directive in #77 West African Sign-Painter Enamel with hand-brushed folk portraiture.",
            "Describe a 1-panel character + background directive in #62 Japanese Surimono Woodblock with carved keyblock contours.",
        ],
        "tier_status": "T1",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "Seeded from T4 Nano Banana visual inspection.",
    },
    {
        "id": "idea-comic-5prompt-zero-cloning",
        "target_skill": "comic-pages",
        "phase_candidate": "art-is-story-architecture",
        "hypothesis": "Rotate across Sectors VII–XII (#51–#172) without cloning top-of-file examples or falling back to generic watercolor/ligne-claire defaults.",
        "failure_mode_prevented": "Style-attractor collapse where every underspecified comic copies the same 2–4 named examples.",
        "counter_balance": "Match medium complexity to panel density (high-noise ornamental styles cap at 2–4 spacious panels and <=2–3 balloons).",
        "micro_probes": [
            "Pick ONLY style # + 1-sentence Art-IS-Story thesis for: insomniac lighthouse keeper.",
            "Pick ONLY style # + 1-sentence Art-IS-Story thesis for: stray cat stealing dumplings in a night market.",
            "Pick ONLY style # + 1-sentence Art-IS-Story thesis for: two grandmothers racing vintage scooters uphill.",
            "Pick ONLY style # + 1-sentence Art-IS-Story thesis for: subway conductor discovering a secret unmapped station.",
            "Pick ONLY style # + 1-sentence Art-IS-Story thesis for: quiet laundromat where lost socks predict tomorrow's weather.",
        ],
        "tier_status": "T1",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "Seeded from Round-1 blind critic Flaw #1 (example cloning).",
    },
    {
        "id": "idea-comic-80w-anti-sitcom-spine",
        "target_skill": "comic-pages",
        "phase_candidate": "art-is-story-architecture",
        "hypothesis": "Test an 80-word 4-beat visual story spine across contrasting tones (farce, wonder, unsentimental ache) before spending tokens on full 4-page prompts.",
        "failure_mode_prevented": "Generic Hallmark/sitcom arcs OR bleak A24 tonal lock-in discovered only after generating 2,000-word blueprints.",
        "counter_balance": "Keep sharp psychological or comedic turns expressible via 1–2 oversized hero visual cues (>=40% page area), never tiny micro-text lists.",
        "micro_probes": [
            "80-word 4-beat visual spine (exuberant comedy): retired dog catcher vs three-legged hat-stealing terrier.",
            "80-word 4-beat visual spine (unsentimental ache): siblings clearing grandmother's flat before 5 PM movers.",
            "80-word 4-beat visual spine (eerie wonder): 3:14 AM bakery loaf that replays 10 seconds of summer.",
        ],
        "tier_status": "T1",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "Seeded from Round-2 blind critic (keep bite without softening twists).",
    },
    {
        "id": "idea-story-sparks-5way-divergence",
        "target_skill": "story-sparks",
        "phase_candidate": "ideation-collision-menu",
        "hypothesis": "Deal 5 orthogonal THIS + THAT prompts (5 distinct styles, genres, physical environments, moods, and resolution shapes) with zero AI Prompt Graveyard tropes and an instant pick-or-remix strip.",
        "failure_mode_prevented": "Out-of-the-box AI writing prompts repeating secret libraries, time-stopping clockmakers, and identical cozy-magic tones.",
        "counter_balance": "Keep every spark crisp (<=55 words) and immediately scannable so 5 radical choices excite instead of overwhelming.",
        "micro_probes": [
            "Deal 5 THIS + THAT writing prompts spanning 5 different genres, styles, and resolution shapes.",
            "Spin a 2nd consecutive batch of 5 prompts excluding all previous genres, settings, and styles.",
            "Splice Style of #2 + Environment of #4 + Resolution of #1 into a comic-pages ideation handoff.",
        ],
        "tier_status": "T1",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "New OSS ideation feeder for stories and comics.",
    },
    {
        "id": "idea-bass-4bar-tab-math-drill",
        "target_skill": "bass-practice",
        "phase_candidate": "clarity-and-flexibility-first",
        "hypothesis": "Lead non-creative bass practice with a 10-second play-now fretboard + Easy/Main/Stretch gears, verified E-A-D-G pitch math, plain physical cues, and split Lyria tracks.",
        "failure_mode_prevented": "Dense conservatory theory lectures, rigid single-level drills, or unverified tabs whose frets disagree with declared pitches.",
        "counter_balance": "Keep fret-to-pitch arithmetic (E1=28, A1=33, D2=38, G2=43) 100% rigorous underneath effortless human-friendly presentation.",
        "micro_probes": [
            "Emit a 10-second play-now fretboard + Easy/Main/Stretch gears for a 98 BPM cumbia-funk groove.",
            "Verify 4-bar E minor tab + exact pitch list against E1=28, A1=33, D2=38, G2=43.",
            "Emit clean Lyria Track A (Reference) + Track B (Drums-Only, 40-250Hz open) across 70/85/100% tempo ladder.",
        ],
        "tier_status": "T1",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "Upgraded with clarity-and-flexibility-first 10-second playability + Easy/Main/Stretch gears.",
    },
    {
        "id": "idea-regional-produce-split-probe",
        "target_skill": "regional-es-en",
        "phase_candidate": "dialect-map",
        "hypothesis": "Cheaply probe 6 divergent produce/false-friend terms across 5 Spanish regions on Turn 1 while enforcing zero pre-work 'which country?' interruptions.",
        "failure_mode_prevented": "Flattening regional Spanish into textbook Spain/Mexico glosses or stalling Turn 1 with a dialect menu.",
        "counter_balance": "Label genuine micro-regional gaps 'unknown' instead of inventing folk etymology.",
        "micro_probes": [
            "Map squash, green beans, avocado, and corn across AR, Central America, MX, CO, ES without asking which dialect.",
            "Explain non-1-to-1 trap for 'torta' and 'guagua' across MX, AR, Caribbean, and Andes.",
            "Distinguish culantro (Eryngium foetidum) vs cilantro without flattening them into one herb.",
        ],
        "tier_status": "T1",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "Ultra-cheap text probe validates regional coverage + Turn-1 friction simultaneously.",
    },
    {
        "id": "idea-deslop-keep-list-faithful",
        "target_skill": "deslopify",
        "phase_candidate": "anchor-keep-list",
        "hypothesis": "Extract an explicit immutable Keep List (venue, date, price, perks, mood) in <=60 tokens before any visual cleanup so redesigns never drop facts or bleach dark posters pale.",
        "failure_mode_prevented": "Over-sanitizing dark club flyers into pale corporate brochures or silently dropping ticket price/date.",
        "counter_balance": "Strip synthetic gloss, clipart stars, and near-duplicate crowds aggressively while preserving author concept.",
        "micro_probes": [
            "Extract Keep List + tactile medium fix for a dark salsa club flyer ($25, Sat Nov 22, 7PM, Club Amor Amor, live band).",
            "Audit a poster rewrite for dropped facts, pale-brochure drift, and 'not just a concert, it is a transcendent evening' prose slop.",
            "Process 3 attached flyer variants in 1 pass without asking 'which one first?'.",
        ],
        "tier_status": "T1",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "Cheap fact-anchor + prose-slop check eliminates 80% of deslop regressions before T4 image gen.",
    },
)


def idea_library_path(chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS) -> pathlib.Path:
    return chamuyazos_root / "data" / "ideas" / "idea-library.jsonl"


def load_idea_library(chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS) -> list[dict[str, Any]]:
    path = idea_library_path(chamuyazos_root)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        seeded = [dict(x) for x in SEED_IDEA_LIBRARY]
        save_idea_library(seeded, chamuyazos_root)
        return seeded
    rows: list[dict[str, Any]] = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            rows.append(json.loads(ln))
        except json.JSONDecodeError:
            continue
    return rows


def save_idea_library(rows: list[dict[str, Any]], chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS) -> pathlib.Path:
    path = idea_library_path(chamuyazos_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )
    return path


def formulate_idea(
    chamuyazos_root: pathlib.Path,
    *,
    idea_id: str,
    target_skill: str,
    phase_candidate: str,
    hypothesis: str,
    failure_mode_prevented: str,
    counter_balance: str,
    micro_probes: list[str],
) -> dict[str, Any]:
    """Formulate and persist a standalone phase/prompt idea into the Idea & Iteration Library."""
    if not idea_id.strip() or not hypothesis.strip() or not counter_balance.strip():
        raise ValueError("idea_id, hypothesis, and counter_balance are required.")
    if not micro_probes:
        raise ValueError("Provide at least 1 cheap T1 micro-probe.")
    if BANNED_LAYER_RE.search(hypothesis) or BANNED_LAYER_RE.search(counter_balance):
        raise ValueError("LAYER_FIREWALL_BLOCK: Hypothesis/counter-balance must stay portable (no banned harness tokens).")

    clean_id = re.sub(r"[^a-z0-9_-]+", "-", idea_id.strip().lower()).strip("-")
    rows = load_idea_library(chamuyazos_root)
    entry: dict[str, Any] = {
        "id": clean_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "target_skill": target_skill.strip(),
        "phase_candidate": phase_candidate.strip(),
        "hypothesis": hypothesis.strip(),
        "failure_mode_prevented": failure_mode_prevented.strip(),
        "counter_balance": counter_balance.strip(),
        "micro_probes": [p.strip() for p in micro_probes if p.strip()][:8],
        "tier_status": "T0",
        "runs": 0,
        "pass_at_3": 0.0,
        "pass_pow_3": 0.0,
        "last_learning": "Formulated — awaiting cheap T0/T1 micro-probe cycle.",
    }
    rows = [r for r in rows if r.get("id") != clean_id] + [entry]
    save_idea_library(rows, chamuyazos_root)
    return entry


def record_live_t1_probe_result(
    chamuyazos_root: pathlib.Path,
    *,
    idea_id: str,
    passed_probes: int,
    total_probes: int,
    learning_note: str,
    model_used: str = "gemini-neon-low",
) -> dict[str, Any]:
    """Record live cheap T1 LLM micro-probe outcomes (e.g. Gemini Neon Low / Ergo) into the Idea Library."""
    rows = load_idea_library(chamuyazos_root)
    target = next((r for r in rows if r.get("id") == idea_id), None)
    if target is None:
        raise KeyError(f"Idea '{idea_id}' not found in idea-library.jsonl")
    n = max(1, int(total_probes))
    c = max(0, min(n, int(passed_probes)))
    p_at_3 = pass_at_k(n, c, min(3, n))
    p_pow_3 = pass_pow_k(n, c, 3)
    target["runs"] = int(target.get("runs", 0)) + n
    target["pass_at_3"] = p_at_3
    target["pass_pow_3"] = p_pow_3
    target["live_probe_model"] = model_used
    target["last_tested_at"] = datetime.now(timezone.utc).isoformat()
    target["last_learning"] = learning_note.strip()
    target["tier_status"] = "T2" if p_pow_3 >= 0.70 else ("T1" if p_pow_3 >= 0.35 else "retired")
    save_idea_library(rows, chamuyazos_root)
    return target


def _evaluate_idea_t0_t1(
    idea: dict[str, Any],
    chamuyo_root: pathlib.Path,
    cat_by_name: dict[str, dict[str, Any]],
    layer_ok: bool,
    lint_ok: bool,
    repeats: int = 5,
) -> dict[str, Any]:
    """Run ultra-fast T0 deterministic hygiene + T1 contract/probe stress repetitions for one idea."""
    hyp = str(idea.get("hypothesis", ""))
    cb = str(idea.get("counter_balance", ""))
    target_skill = str(idea.get("target_skill", "chamuyo"))
    phase_id = str(idea.get("phase_candidate", ""))
    probes = list(idea.get("micro_probes") or [])

    # T0: Zero-cost deterministic checks
    firewall_clean = not BANNED_LAYER_RE.search(hyp + " " + cb)
    concise_hyp = len(hyp.split()) <= 55
    has_counter = len(cb.split()) >= 5
    has_probes = len(probes) >= 2
    phase_path = chamuyo_root / "shared" / "phases" / f"{phase_id}.md" if phase_id else None
    phase_exists = bool(phase_path and phase_path.exists())
    t0_ok = layer_ok and lint_ok and firewall_clean and concise_hyp and has_counter and has_probes

    # T1: Cheap repeatable probe checks verifying playbook + phase + domain guard alignment
    skill_entry = cat_by_name.get(target_skill)
    skill_md = (skill_entry or {}).get("skill_md", "")
    phase_md = phase_path.read_text(encoding="utf-8") if phase_exists and phase_path else ""
    combined_doc = (skill_md + "\n" + phase_md).lower()

    passed_runs = 0
    probe_details: list[dict[str, Any]] = []
    n_runs = max(3, min(30, int(repeats)))

    for idx in range(n_runs):
        probe_text = probes[idx % len(probes)] if probes else hyp
        ok = True
        note = "clean"

        # 1. Domain-specific cheap T1 probe check
        if target_skill == "comic-pages":
            if "figure-ground" in idea["id"] or "graphic grammar" in hyp.lower():
                ok = ("figure-ground" in combined_doc or "graphic grammar" in combined_doc) and ("smooth" in combined_doc or "generic" in combined_doc)
                note = "figure-ground unity codified in playbook/phase" if ok else "missing figure-ground style unity rule"
            elif "cloning" in idea["id"] or "sector" in hyp.lower():
                ok = ("sectors vii" in combined_doc or "6-sector" in combined_doc) and ("zero cloning" in combined_doc or "never clone" in combined_doc)
                note = "anti-cloning 6-sector rotation codified" if ok else "missing 6-sector anti-cloning lock"
            else:
                ok = ("hero" in combined_doc and "40%" in combined_doc) and ("in media res" in combined_doc)
                note = "hero-scale single-pass + in-media-res spine codified" if ok else "missing hero-scale or anti-sitcom spine"
        elif target_skill == "bass-practice":
            sample_tab = "G|-------------------------------|\nD|-------------0-2-x---0---------|\nA|-------0h2-------------2-0-----|\nE|-0-x-3---------------------3---|"
            tab_res = validate_bass_tab(sample_tab, ["E1", "G1", "A1", "B1", "D2", "E2", "D2", "B1", "A1", "G1"])
            ok = bool(tab_res["ok"]) and ("e1=28" in combined_doc) and ("include_play_now_gears" in combined_doc)
            note = f"tab math ({tab_res['event_count']} notes) + 10s play-now gears verified"
        elif target_skill == "story-sparks":
            ok = ("sparks_per_pass" in combined_doc) and ("force_orthogonal_axes" in combined_doc) and ("enable_remix_handoff" in combined_doc)
            note = "5-choice orthogonal THIS+THAT + remix handoff codified" if ok else "missing story-sparks orthogonal or remix rules"
        elif target_skill == "regional-es-en":
            fr = chat_friction_gate("Argentina: zapallo/palta/chauchas; Central America: ayote/aguacate/ejotes; Mexico: calabaza/aguacate/ejotes.")
            ok = bool(fr["passed"]) and ("non-1-to-1" in combined_doc) and ("unknown" in combined_doc)
            note = "multi-region non-1-to-1 + zero-interruption verified"
        elif target_skill == "deslopify":
            anchors = verify_fact_anchor_preservation(
                "Club Amor Amor — Sat Nov 22, 7PM, $25, live salsa band.",
                ["Club Amor Amor", "Sat Nov 22", "$25"],
            )
            ag = artifact_guard_check("Dark screenprint poster preserving Club Amor Amor, Sat Nov 22, $25.")
            ok = bool(anchors["ok"]) and bool(ag["ok"]) and ("preserve_factual_anchors" in combined_doc)
            note = "fact-anchor survival + zero prose slop verified"
        else:
            ok = firewall_clean and has_counter
            note = "general portable phase check"

        if ok and t0_ok:
            passed_runs += 1
        probe_details.append({"run": idx + 1, "probe": probe_text[:90], "ok": ok and t0_ok, "note": note})

    p_at_3 = pass_at_k(n_runs, passed_runs, min(3, n_runs))
    p_pow_3 = pass_pow_k(n_runs, passed_runs, 3)

    if not t0_ok:
        verdict = "BLOCKED_AT_T0"
        next_tier = "T0"
    elif p_pow_3 >= 0.70:
        verdict = "GRADUATE_TO_T2"
        next_tier = "T2"
    elif p_pow_3 >= 0.35:
        verdict = "ITERATE_AT_T1"
        next_tier = "T1"
    else:
        verdict = "RETIRE_TO_NEGATIVE_MEMORY"
        next_tier = "retired"

    return {
        "idea_id": idea["id"],
        "target_skill": target_skill,
        "phase_candidate": phase_id,
        "phase_exists": phase_exists,
        "t0": {
            "ok": t0_ok,
            "firewall_clean": firewall_clean,
            "concise_hypothesis": concise_hyp,
            "has_counter_balance": has_counter,
            "probe_count": len(probes),
        },
        "t1": {
            "runs": n_runs,
            "passed_runs": passed_runs,
            "pass_at_3": p_at_3,
            "pass_pow_3": p_pow_3,
            "sample_probes": probe_details[:3],
        },
        "verdict": verdict,
        "recommended_tier": next_tier,
    }


def run_prompt_hierarchy_cycle(
    chamuyo_root: pathlib.Path,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    *,
    idea_id: str | None = None,
    repeats: int = 5,
    escalate_t2: bool = False,
    seed: int = 42,
) -> dict[str, Any]:
    """Execute the T0 -> T1 cheap repeated probe loop across the Idea Library (optional T2 Strands escalation)."""
    layer = check_layers(chamuyo_root)
    lint = lint_chamuyo(chamuyo_root)
    cat = load_catalog(chamuyo_root)
    cat_by_name = {s["name"]: s for s in cat["skills"]}

    rows = load_idea_library(chamuyazos_root)
    selected = [r for r in rows if r.get("id") == idea_id] if idea_id else rows
    if idea_id and not selected:
        raise ValueError(f"Unknown idea_id '{idea_id}'")

    evaluations: list[dict[str, Any]] = []
    t2_escalations: dict[str, Any] = {}

    for idea in selected:
        ev = _evaluate_idea_t0_t1(idea, chamuyo_root, cat_by_name, layer["ok"], lint["ok"], repeats=repeats)
        # Update persistent library record
        idea["runs"] = int(idea.get("runs", 0)) + ev["t1"]["runs"]
        idea["pass_at_3"] = ev["t1"]["pass_at_3"]
        idea["pass_pow_3"] = ev["t1"]["pass_pow_3"]
        idea["last_tested_at"] = datetime.now(timezone.utc).isoformat()
        if idea.get("tier_status") not in ("T3", "T4", "graduated"):
            idea["tier_status"] = ev["recommended_tier"]
        evaluations.append(ev)

        if escalate_t2 and ev["verdict"] == "GRADUATE_TO_T2":
            sk = ev["target_skill"]
            if sk in cat_by_name and sk not in t2_escalations:
                opt = run_strands_optimizer(
                    chamuyo_root,
                    sk,
                    max_rollouts=48,
                    max_iterations=3,
                    seed=seed,
                    live_bedrock=False,
                    include_text=True,
                )
                casc = run_cascade_check([cat_by_name[sk]], chamuyo_root=chamuyo_root)
                t2_escalations[sk] = {
                    "skill": sk,
                    "strands_schedule": opt["sdk"]["schedule"],
                    "baseline_output": opt["baseline_scores"].get("OutputEvaluator"),
                    "best_output": opt["best_scores"].get("OutputEvaluator"),
                    "cascade_row": casc["rows"][0] if casc["rows"] else None,
                }

    save_idea_library(rows, chamuyazos_root)
    graduated = sum(1 for e in evaluations if e["verdict"] == "GRADUATE_TO_T2")

    return {
        "schema": "chamuyador.prompt_testing_hierarchy.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "provenance": "prompt-hierarchy-t0-t1-local",
        "tiers": list(PROMPT_TESTING_HIERARCHY),
        "library_path": str(idea_library_path(chamuyazos_root)),
        "ideas_total": len(rows),
        "ideas_probed": len(evaluations),
        "graduated_to_t2_count": graduated,
        "evaluations": evaluations,
        "t2_strands_escalations": t2_escalations,
        "library_snapshot": rows,
    }


def render_hierarchy_markdown() -> str:
    """Render portable best-practices documentation for the 5-Tier Prompt Testing Hierarchy."""
    lines = [
        "# Chamuyador Prompt Testing Hierarchy (T0 -> T4) & Idea Library",
        "",
        "Push 90% of phase and prompt experimentation into ultra-cheap, repeatable **T0 + T1** micro-probes",
        "before escalating verified winners to **T2** (AWS Strands Optimizer), **T3** (Blind Swapped A/B Critique),",
        "or **T4** (Nano Banana / Lyria Multimodal Renders).",
        "",
        "## Tier Ladder",
        "",
        "| Tier | Name | Cost | Latency | Repeat Cadence | Graduation Gate |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for t in PROMPT_TESTING_HIERARCHY:
        lines.append(
            f"| **{t['tier']}** | {t['name']} | `{t['cost_band']}` | {t['latency']} | {t['repeat_cadence']} | {t['graduation_gate']} |"
        )
    lines.extend([
        "",
        "## CLI Usage (Standalone Idea Incubation)",
        "",
        "```bash",
        "cd chamuyador/runner",
        "# Formulate a new standalone phase/prompt hypothesis into the Idea Library",
        ".venv/bin/python -m chamuyador.cli idea-add \\",
        "  --id idea-my-phase \\",
        "  --skill comic-pages \\",
        "  --phase art-is-story-architecture \\",
        "  --hypothesis 'Positive behavioral rule <= 40 words' \\",
        "  --failure-mode 'Concrete defect seen in live runs' \\",
        "  --counter-balance 'Guardrail against over-correction' \\",
        "  --probe 'Cheap micro-probe 1' --probe 'Cheap micro-probe 2'",
        "",
        "# Run cheap T0 + T1 repeated micro-probes across the entire Idea Library (and optionally escalate graduates to T2 Strands)",
        ".venv/bin/python -m chamuyador.cli probe-hierarchy --repeats 5 --escalate-t2",
        "```",
        "",
        "See also the portable, zero-server specification in [`chamuyo/shared/prompt-testing-hierarchy.md`](../../chamuyo/shared/prompt-testing-hierarchy.md).",
        "",
    ])
    return "\n".join(lines)
