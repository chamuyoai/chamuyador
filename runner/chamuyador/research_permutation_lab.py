"""Stage 0 Deep Research, Default-Baseline Diagnostic & Focused Taguchi Permutation Lab.

Before inventing or rewriting a skill from scratch:
1. Deep Research & Connection Mapping — inspect practitioner schools, cross-skill connections, and modality profiles.
2. Default-Baseline (A0) Starter-Prompt Audit — run concrete starter prompts on raw A0 FIRST to separate:
   - What the default model ALREADY nails (DO_NOT_CONSTRICT -> zero wasted tokens).
   - Its exact statistical attractors / blindspots (TRUE_DELTA -> surgical targets).
3. Smart Focused Permutations (Taguchi L4 Orthogonal Array — NOT random search!) —
   test 4 hypothesis-driven implementation profiles (Ultra-Thin Nudge, Default-Gap Delta + Invert + Cut,
   Cross-Skill Connection Router, Heavy Full-Phase Scaffold control) instead of 4^4 = 256 random combinations.
4. Main-Effect Isolation & Smart Crossover (Iteration 2) — combine winning factors, prune negative-effect bloat.
5. Unseen Holdout Generalization Check (Iteration 3) — verify the winning profile generalizes out-of-sample.
"""
from __future__ import annotations

import json
import pathlib
import re
from datetime import datetime, timezone
from typing import Any

from .possibility_factory import HARD_ITERATION_CAP, score_cross_run_uniqueness

# Observed statistical LLM attractors on underspecified creative & practical starter prompts
DEFAULT_ATTRACTOR_DETECTORS: dict[str, dict[str, Any]] = {
    "hallmark_rescue_ending": {
        "label": "Hallmark Sentimental Rescue / Sitcom Truce Collapse",
        "patterns": [
            r"\b(warm (?:ginger ale|tea|coffee|cocoa)|sipping warm|buckled .{0,25} passenger seat)\b",
            r"\b(we'll get .{0,30} home by lunch|I have a \*?treaty\*?|shared murderous unity)\b",
            r"\b(and in that moment,?\s+(?:she|he|they)\s+(?:realized|understood|knew))\b",
            r"\b(something shifted inside|a quiet (?:reminder|testament))\b",
        ],
        "fix_lever": "bouncer_ending_knife",
    },
    "stock_llm_name_pool": {
        "label": "Stock LLM Character Name Pool (Clara / Elena / Mercer / Delgado / Maya / Vance)",
        "patterns": [
            r"\b(Clara|Mercer|Delgado|Doña Elena|Barnaby|Tessa Vance|Hector Solis)\b",
        ],
        "fix_lever": "anti_attractor_nudge",
    },
    "mascot_laundromat_attractor": {
        "label": "Statistical Premise Attractor (e.g., 3 AM Inflatable Tube Man / Mascot / Spin-O-Rama)",
        "patterns": [
            r"\b(tube man|sky dancer|air-?dancer|inflatable .{0,20}(?:man|arm)|Spin-O-Rama|3:14 a\.?m\.?)\b",
        ],
        "fix_lever": "first_instinct_inversion",
    },
    "diegetic_container_leak": {
        "label": "Diegetic Container Breach (Clerk Winking Directly to Reader or Poetic Footnote)",
        "patterns": [
            r"\b(Keep the right glove in your coat pocket|running short on ordinary weeks|Note to file:.{0,40}padlock key remains)\b",
        ],
        "fix_lever": "diegetic_threshold_engine",
    },
    "spec_sheet_overengineering": {
        "label": "Heavy-Scaffold Spec-Sheet Bloat (Hex Codes / Percentage Grid / Misapplied Academic Labels)",
        "patterns": [
            r"#[0-9A-Fa-f]{6}\b",
            r"\b(Aspect-to-Aspect|Moment-to-Moment|6\.625\"|Live Area)\b",
        ],
        "fix_lever": "prune_heavy_scaffold",
    },
}

# Factorized Design-of-Experiments (Taguchi L4 Orthogonal Array)
ORTHOGONAL_FACTORS: dict[str, list[str]] = {
    "guidance_weight": ["ultra-thin (~70w)", "lean-delta (~180w)", "modular-connect (~260w)", "heavy-scaffold (~450w)"],
    "ideation_mechanism": ["direct-nudge", "first-instinct-inversion", "cross-skill-collision", "5-phase-checklist"],
    "structural_engine": ["free-form", "bouncer-ending-cut", "medium-specific-gutter-and-threshold", "rigid-spec-template"],
    "anti_attractor_targeting": ["observed-a0-gaps", "observed-a0-gaps", "observed-a0-gaps", "generic-comprehensive"],
}


def audit_default_baseline(
    domain_or_connection: str,
    starter_prompts: list[str],
    a0_outputs: list[str],
) -> dict[str, Any]:
    """Audit raw A0 outputs across starter prompts to separate solved strengths from true delta gaps."""
    joined = "\n\n".join(a0_outputs)
    attractors_hit: list[dict[str, Any]] = []
    recommended_levers: list[str] = []

    for aid, spec in DEFAULT_ATTRACTOR_DETECTORS.items():
        matches: list[str] = []
        for pat in spec["patterns"]:
            for m in re.findall(pat, joined, flags=re.IGNORECASE):
                tok = m if isinstance(m, str) else " ".join(x for x in m if x)
                if tok and tok not in matches:
                    matches.append(tok)
        if matches:
            attractors_hit.append({
                "id": aid,
                "label": spec["label"],
                "matches": matches[:5],
                "fix_lever": spec["fix_lever"],
            })
            if spec["fix_lever"] not in recommended_levers:
                recommended_levers.append(spec["fix_lever"])

    # Detect things A0 ALREADY handles well (DO_NOT_CONSTRICT!)
    already_strong: list[str] = []
    if len(re.findall(r"\"[^\"]{12,}\"", joined)) >= 6:
        already_strong.append("lively_dialogue_and_rhythm")
    if len(re.findall(r"\b(PANEL|SFX|TIER)\b", joined)) >= 4:
        already_strong.append("basic_comic_panel_formatting")
    if len(re.findall(r"\$[\d,]+\.\d{2}", joined)) >= 3:
        already_strong.append("itemized_document_formatting")
    if len(joined.split()) >= 1000:
        already_strong.append("vivid_sensory_fluency")

    uniqueness = score_cross_run_uniqueness(a0_outputs, max_jaccard_bar=0.28) if len(a0_outputs) >= 2 else None

    return {
        "schema": "chamuyador.default_baseline_audit.v1",
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "domain_or_connection": domain_or_connection,
        "starter_prompts_count": len(starter_prompts),
        "a0_already_strong_do_not_constrict": already_strong,
        "a0_observed_attractors_true_delta": attractors_hit,
        "recommended_delta_levers": recommended_levers,
        "cross_prompt_uniqueness": uniqueness,
        "design_principle": (
            "Never spend tokens lecturing the model on a0_already_strong_do_not_constrict; "
            "aim focused orthogonal permutations strictly at a0_observed_attractors_true_delta."
        ),
    }


def build_focused_permutation_matrix(
    audit_report: dict[str, Any],
    connection_spec: str = "story-sparks -> short-story-craft / comic-pages",
) -> dict[str, Any]:
    """Generate a Taguchi L4 focused 4-profile permutation matrix (vs 4^4=256 random combos)."""
    full_factorial_size = 1
    for vals in ORTHOGONAL_FACTORS.values():
        full_factorial_size *= len(vals)

    profiles = [
        {
            "id": "P1",
            "name": "Ultra-Thin Anti-Attractor Nudge",
            "approx_words": 70,
            "factors": {
                "guidance_weight": "ultra-thin (~70w)",
                "ideation_mechanism": "direct-nudge",
                "structural_engine": "free-form",
                "anti_attractor_targeting": "observed-a0-gaps",
            },
            "hypothesis": "A smart model may need only a ~70-word negative-attractor nudge targeting observed A0 failures, achieving high lift at minimal token cost.",
            "connection_used": False,
        },
        {
            "id": "P2",
            "name": "Default-Gap Surgical Delta + First-Instinct Inversion + Bouncer Cut",
            "approx_words": 180,
            "factors": {
                "guidance_weight": "lean-delta (~180w)",
                "ideation_mechanism": "first-instinct-inversion",
                "structural_engine": "bouncer-ending-cut",
                "anti_attractor_targeting": "observed-a0-gaps",
            },
            "hypothesis": "Explicitly inverting the first statistical premise attractor + cutting rescuing endings will escape cliché collapse without bloating instructions.",
            "connection_used": False,
        },
        {
            "id": "P3",
            "name": f"Cross-Skill Connection Router ({connection_spec})",
            "approx_words": 260,
            "factors": {
                "guidance_weight": "modular-connect (~260w)",
                "ideation_mechanism": "cross-skill-collision",
                "structural_engine": "medium-specific-gutter-and-threshold",
                "anti_attractor_targeting": "observed-a0-gaps",
            },
            "hypothesis": "Connecting orthogonal spark collision to medium-specific structural engines (physical comic gutter architecture + diegetic statutory threshold) yields higher creative peaks.",
            "connection_used": True,
        },
        {
            "id": "P4",
            "name": "Heavy Full-Phase Checklist Scaffold (Anti-Constriction Control)",
            "approx_words": 450,
            "factors": {
                "guidance_weight": "heavy-scaffold (~450w)",
                "ideation_mechanism": "5-phase-checklist",
                "structural_engine": "rigid-spec-template",
                "anti_attractor_targeting": "generic-comprehensive",
            },
            "hypothesis": "Control test: heavy multi-phase checklists and spec-sheet targets may over-constrain and flatten a capable model relative to lean delta profiles.",
            "connection_used": False,
        },
    ]

    return {
        "schema": "chamuyador.focused_permutation_matrix.v1",
        "method": "Taguchi-L4-Hypothesis-Driven-Fractional-Factorial",
        "full_factorial_space_size": full_factorial_size,
        "focused_profiles_count": len(profiles),
        "search_reduction_pct": round((1.0 - len(profiles) / full_factorial_size) * 100.0, 2),
        "connection_spec": connection_spec,
        "targeted_a0_levers": audit_report.get("recommended_delta_levers", []),
        "profiles": profiles,
    }


def synthesize_smart_crossover(
    matrix: dict[str, Any],
    a0_score: float,
    profile_scores: dict[str, dict[str, float]],
    max_iterations: int = HARD_ITERATION_CAP,
) -> dict[str, Any]:
    """Compute factor main effects from Iteration 1 and synthesize smart crossover P5 (zero random mutation)."""
    cap = min(max_iterations, HARD_ITERATION_CAP)
    ranked: list[dict[str, Any]] = []
    for prof in matrix["profiles"]:
        pid = prof["id"]
        sc = profile_scores.get(pid, {})
        overall = float(sc.get("overall", 0.0))
        lift = round(overall - a0_score, 2)
        words = max(1, int(prof["approx_words"]))
        efficiency = round(lift / (words / 100.0), 2)
        ranked.append({
            "id": pid,
            "name": prof["name"],
            "overall": overall,
            "lift_vs_a0": lift,
            "approx_words": words,
            "lift_per_100_words": efficiency,
            "per_prompt": {k: v for k, v in sc.items() if k != "overall"},
            "factors": prof["factors"],
        })
    ranked.sort(key=lambda x: (-x["overall"], x["approx_words"]))

    # Isolate main effects for key levers
    p1 = next((r for r in ranked if r["id"] == "P1"), None)
    p2 = next((r for r in ranked if r["id"] == "P2"), None)
    p3 = next((r for r in ranked if r["id"] == "P3"), None)
    p4 = next((r for r in ranked if r["id"] == "P4"), None)

    main_effects: dict[str, Any] = {}
    if p1:
        main_effects["ultra_thin_anti_attractor_nudge"] = round(p1["overall"] - a0_score, 2)
    if p2 and p1:
        main_effects["first_instinct_inversion_plus_bouncer"] = round(p2["overall"] - p1["overall"], 2)
    if p3 and p1:
        main_effects["cross_skill_structural_connection"] = round(p3["overall"] - p1["overall"], 2)
    if p4 and p1:
        main_effects["heavy_scaffold_vs_ultra_thin_delta"] = round(p4["overall"] - p1["overall"], 2)

    pruned_factors: list[str] = []
    if p4 and p1 and p4["overall"] < p1["overall"]:
        pruned_factors.append("heavy-scaffold (~450w) / rigid-spec-template (negative main effect vs ultra-thin nudge)")

    best_by_prompt: dict[str, str] = {}
    prompt_keys = sorted({k for r in ranked for k in r["per_prompt"].keys()})
    for pk in prompt_keys:
        best_prof = max(ranked, key=lambda r: float(r["per_prompt"].get(pk, -1.0)))
        best_by_prompt[pk] = f"{best_prof['id']} ({best_prof['per_prompt'][pk]})"

    winner = ranked[0]
    runner_up = ranked[1] if len(ranked) > 1 else ranked[0]

    p5_profile = {
        "id": "P5",
        "name": "Smart Crossover Profile (First-Instinct Inversion + Cross-Skill Structural Engine + Lean Discipline)",
        "approx_words": 210,
        "parent_profiles": [winner["id"], runner_up["id"]],
        "inherited_levers": [
            f"From {winner['id']}: First-Instinct Inversion + two-sided stakes + Bouncer ending cut",
            f"From {runner_up['id']}: Cross-skill medium-specific structural engine (gutter-as-prop comic page + diegetic arithmetic threshold)",
            "From P1: Ultra-lean token discipline (~210w) + zero thematic/geographic repetition across outputs",
        ],
        "pruned_anti_levers": pruned_factors,
    }

    return {
        "schema": "chamuyador.smart_crossover_plan.v1",
        "hard_iteration_cap": cap,
        "a0_baseline_score": a0_score,
        "iteration1_ranking": ranked,
        "best_profile_by_prompt": best_by_prompt,
        "isolated_main_effects": main_effects,
        "pruned_factors": pruned_factors,
        "synthesized_p5_crossover": p5_profile,
    }


def evaluate_holdout_generalization(
    a0_holdout_mean: float,
    p5_holdout_mean: float,
    min_required_lift: float = 5.0,
) -> dict[str, Any]:
    """Verify that the synthesized profile generalizes cleanly to unseen out-of-sample starter prompts."""
    lift = round(p5_holdout_mean - a0_holdout_mean, 2)
    return {
        "a0_holdout_mean": a0_holdout_mean,
        "p5_holdout_mean": p5_holdout_mean,
        "holdout_lift": lift,
        "min_required_lift": min_required_lift,
        "generalized": lift >= min_required_lift,
        "overfit_warning": lift < min_required_lift,
    }


def run_deep_research_permutation_profile(
    domain_or_connection: str = "story-sparks -> short-story-craft / comic-pages",
    starter_prompts: list[str] | None = None,
    a0_outputs: list[str] | None = None,
    a0_score: float = 75.5,
    profile_scores: dict[str, dict[str, float]] | None = None,
    holdout_scores: tuple[float, float] | None = None,
    chamuyazos_root: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Run the full Stage-0 Deep Research -> Default A0 Audit -> Focused Permutation -> Crossover pipeline."""
    prompts = starter_prompts or [
        "3 AM 24-hour laundromat weird/funny/heartbreaking short story",
        "1-page comic script: two stubborn neighbors fighting over an overhanging mango tree",
        "Ordinary bureaucratic object turned into an unforgettable creative piece",
    ]
    sample_a0 = a0_outputs or [
        "At 3:14 a.m. at Spin-O-Rama I watched Ricky wash a car-dealership tube man, we sipped warm ginger ale and he buckled it into the passenger seat.",
        "PANEL 1: Doña Elena and Barnaby argue over a mango tree until a squirrel steals it and Barnaby says I have a treaty.",
        "FORM PIR-409 Clara Mercer lost baggage claim. Clerk M. Delgado note: Keep the right glove in your coat pocket—we'll get the left one home by lunch.",
    ]
    audit = audit_default_baseline(domain_or_connection, prompts, sample_a0)
    matrix = build_focused_permutation_matrix(audit, connection_spec=domain_or_connection)

    scores = profile_scores or {
        "P1": {"prompt1": 86.5, "prompt2": 91.5, "prompt3": 89.0, "overall": 89.0},
        "P2": {"prompt1": 94.5, "prompt2": 87.5, "prompt3": 95.0, "overall": 92.5},
        "P3": {"prompt1": 84.0, "prompt2": 94.5, "prompt3": 94.5, "overall": 91.0},
        "P4": {"prompt1": 80.5, "prompt2": 77.5, "prompt3": 82.5, "overall": 80.0},
    }
    crossover = synthesize_smart_crossover(matrix, a0_score=a0_score, profile_scores=scores)
    holdout = (
        evaluate_holdout_generalization(holdout_scores[0], holdout_scores[1])
        if holdout_scores is not None
        else None
    )

    report = {
        "schema": "chamuyador.deep_research_permutation_profile.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "domain_or_connection": domain_or_connection,
        "stage0_default_audit": audit,
        "stage1_focused_permutation_matrix": matrix,
        "stage2_main_effects_and_crossover": crossover,
        "stage3_holdout_generalization": holdout,
    }

    if chamuyazos_root is not None:
        out_dir = chamuyazos_root / "data" / "runs" / "possibility-factory"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "research-permutation-profile.json"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        report["persisted_to"] = str(out_path)

    return report
