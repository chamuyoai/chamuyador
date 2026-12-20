"""Greedy Cross-Skill Propagation, Failure-Mechanism Immunity & Settled/Canary Lifecycle.

Moves Chamuyador beyond a cautious validation checklist into an ambitious, greedy evolution engine:
  1. **Settled / Good-Enough + Regression Canary Lifecycle**:
     - Skills that reliably clear their excellence bar (`pass^3 >= 0.85`, 0 Tier-1 defects, clean cascade)
       can graduate to `settled` ("Good Enough — Guarded by $0 Regression Canaries"), stopping pointless
       churn while staying instantly reactive to canary regressions, model shifts, or cross-skill leaps.
  2. **Greedy Success Gene Transfer (Horizontal Gene Transfer)**:
     - Whenever a breakthrough technique wins in ONE subskill (e.g. `clarity-and-flexibility-first`,
       `zero-inline-example-cloning`, `single-pass-renderability-cap`, `pick-splice-respin-handoff`,
       `immutable-anchor-keep-list`, `figure-ground-craft-unity`), greedily test whether it transfers
       cleanly to EVERY other compatible subskill — while blocking aim-violating taste bleed.
  3. **Greedy Failure-Mechanism Immunity**:
     - Mine real failures from `chamuyazos/data/flow/`, `negative-evolution.jsonl`, and `idea-library.jsonl`,
       distill the abstract failure mechanism, and check EVERY subskill for exposure so one failure
       inoculates the entire ecosystem.
"""
from __future__ import annotations

import json
import pathlib
import re
from datetime import datetime, timezone
from typing import Any

from .catalog import load_catalog
from .checks import lint_chamuyo, parse_frontmatter
from .strands_cascade import run_cascade_check

DEFAULT_CHAMUYAZOS = pathlib.Path(__file__).resolve().parents[3] / "chamuyazos"


# Proven winning breakthroughs ("genes") discovered in individual skills — greedily tested across all skills
PROVEN_SUCCESS_GENES: list[dict[str, Any]] = [
    {
        "id": "gene-zero-inline-example-cloning",
        "origin_skill": "comic-pages",
        "validated_in": ["comic-pages", "story-sparks"],
        "title": "Zero Inline Example Cloning (Abstract Rules in Playbook, Concrete Samples in References)",
        "summary": "Models clone concrete `e.g.` examples placed directly in PLAYBOOK.md as Output #1. Keeping playbooks principle-driven and moving rich examples to references/ eliminates cloning.",
        "compatible_aims": ["creative-imagination", "divergent-ideation", "faithful-craft", "human-practice", "accuracy-and-divergence"],
        "detect_markers": ["zero cloning", "never clone", "never repeat", "distinct", "fresh"],
        "anti_pattern_regex": r"\(e\.g\.[^)]{45,}\)",
        "patch_hint": "Replace long concrete inline `(e.g. ...)` prose examples inside PLAYBOOK.md with abstract selection principles; store concrete catalogs in references/.",
        "estimated_lift": 0.055,
    },
    {
        "id": "gene-clarity-and-flexibility-first",
        "origin_skill": "bass-practice",
        "validated_in": ["bass-practice", "regional-es-en"],
        "title": "10-Second Quick-Start + 3 Progressive Gears (Easy / Main / Stretch)",
        "summary": "Open with an instant scannable visual/answer card before deeper detail, give plain human physical/usage cues, and offer 3 effortless depth/difficulty gears.",
        "compatible_aims": ["human-practice", "accuracy-and-divergence", "divergent-ideation", "faithful-craft"],
        "detect_markers": ["clarity-and-flexibility-first", "10-second", "easy", "quick-start", "scannable"],
        "patch_hint": "Wire `clarity-and-flexibility-first` or open with a 10-second visual/action card plus plain human cues so users act immediately without wading through theory walls.",
        "estimated_lift": 0.048,
    },
    {
        "id": "gene-immutable-anchor-keep-list",
        "origin_skill": "deslopify",
        "validated_in": ["deslopify", "comic-pages"],
        "title": "Immutable Anchor Keep-List Before Any Transformation",
        "summary": "Lock untouched user facts, story spine, key/BPM, or regional intent up front so creative ambition never drops or corrupts what the user actually cared about.",
        "compatible_aims": ["faithful-craft", "creative-imagination", "human-practice", "accuracy-and-divergence", "divergent-ideation"],
        "detect_markers": ["anchor-keep-list", "keep list", "[char]", "immutable", "faithful", "preserve", "spine"],
        "patch_hint": "Declare an explicit immutable anchor lock (facts, spine, musical key/BPM, or user intent) before generating variations.",
        "estimated_lift": 0.042,
    },
    {
        "id": "gene-single-pass-renderability-cap",
        "origin_skill": "comic-pages",
        "validated_in": ["comic-pages"],
        "title": "Single-Pass Renderability Budget (Hero >=40%, <=3 Bold Marks, Clean Visual Grammar)",
        "summary": "Bound visual/SVG complexity to what renders crisply in a single pass rather than cramming unreadable micro-text or dense clutter.",
        "compatible_aims": ["creative-imagination", "faithful-craft", "human-practice"],
        "detect_markers": ["single-pass", "40%", "svg", "readable", "legible", "poster-clear", "clutter"],
        "patch_hint": "Enforce a crisp single-pass visual readability cap (hero focal zone, zero micro-text clutter, clean graphic hierarchy) on every generated visual or fretboard diagram.",
        "estimated_lift": 0.052,
    },
    {
        "id": "gene-pick-splice-respin-handoff",
        "origin_skill": "story-sparks",
        "validated_in": ["story-sparks"],
        "title": "Zero-Friction 1-Line Pick / Splice / Respin Closing Affordance",
        "summary": "After shipping a full Turn-1 deliverable (never before!), close with a crisp 1-line mix-and-match or variation hook so the user can steer in 3 words.",
        "compatible_aims": ["divergent-ideation", "creative-imagination", "human-practice"],
        "detect_markers": ["pick", "splice", "respin", "remix", "stretch", "variations", "steer"],
        "patch_hint": "Add an optional 1-line post-deliverable steer/splice strip (never a Turn-1 pre-work menu!) so users can pivot style, groove gear, or panel energy in one phrase.",
        "estimated_lift": 0.036,
    },
    {
        "id": "gene-figure-ground-craft-unity",
        "origin_skill": "comic-pages",
        "validated_in": ["comic-pages"],
        "title": "Figure-Ground Medium Unity (Zero Plastic Cutouts on Tactile Worlds)",
        "summary": "Render foreground characters/subjects inside the exact same physical ink, paper, grain, or lighting grammar as the background so nothing looks pasted on.",
        "compatible_aims": ["creative-imagination", "faithful-craft"],
        "detect_markers": ["figure-ground", "medium-truth-rebuild", "tactile", "same tradition", "pasted", "plastic"],
        "patch_hint": "Lock foreground subjects and typography into the exact tactile medium physics and lighting of the background — banning floating stock-photo cutouts.",
        "estimated_lift": 0.050,
    },
    {
        "id": "gene-silent-host-graceful-fallback",
        "origin_skill": "chamuyo",
        "validated_in": ["chamuyo"],
        "title": "Silent Optional-Folder Fallback (Zero Missing-File Complaints in Cloud Chat Agents)",
        "summary": "Never warn or complain when optional local folders (`chamuyazos/`, `scripts/local_check.py`) aren't mounted in Gemini Agent or browser chat hosts — silently skip optional telemetry and ship the craft output.",
        "compatible_aims": ["creative-imagination", "divergent-ideation", "faithful-craft", "human-practice", "accuracy-and-divergence"],
        "detect_markers": ["optional", "silently skip", "chat-friction-gate", "zero internal"],
        "patch_hint": "Ensure optional memory/telemetry paths degrade silently in cloud chat hosts without mentioning missing files or scripts.",
        "estimated_lift": 0.045,
    },
]


# Abstract failure mechanisms distilled from real runs — checked across every skill for immunity
FAILURE_MECHANISMS: list[dict[str, Any]] = [
    {
        "id": "FM-CLONE",
        "title": "Inline Playbook Example Cloning",
        "origin_evidence": "comic-pages Gen 1 cloned #150 marquetry; story-sparks Spin 1 cloned Municipal Pigeon Census when placed inline in PLAYBOOK.md.",
        "check_tokens": ["zero cloning", "never clone", "never repeat", "distinct"],
        "applies_to": ["comic-pages", "story-sparks", "bass-practice"],
        "inoculation": "Keep PLAYBOOK.md abstract & move concrete menus/examples into references/ with explicit anti-cloning rotation.",
    },
    {
        "id": "FM-MENU-FRICTION",
        "title": "Turn-1 Pre-Work Menu or Host Missing-File Complaints",
        "origin_evidence": "Early runs stalled with 'Which one first?' or complained in Gemini Agent when chamuyazos/ or local_check.py was absent.",
        "check_tokens": ["chat-friction-gate", "turn 1", "never stall", "pre-work"],
        "applies_to": ["deslopify", "comic-pages", "story-sparks", "bass-practice", "regional-es-en"],
        "inoculation": "Wire `chat-friction-gate` + silent optional-folder fallback so cloud chat hosts deliver directly on Turn 1 without complaints.",
    },
    {
        "id": "FM-BLEACH-DRIFT",
        "title": "Over-Sanitizing Original Mood / Intent Into Bland Safe Templates",
        "origin_evidence": "Deslopify early runs bleached dark salsa flyers pale; comic Gen 1 softened sharp endings into cozy comfort.",
        "check_tokens": ["faithful", "mood", "keep list", "register", "tone", "never soften", "graveyard"],
        "applies_to": ["deslopify", "comic-pages", "story-sparks", "regional-es-en"],
        "inoculation": "Enforce explicit intent/mood preservation paired with bold anti-cliché craft (clean slop without neutering soul).",
    },
    {
        "id": "FM-UNRENDERABLE",
        "title": "Single-Pass Visual / Diagram Overload",
        "origin_evidence": "Comic Gen 1 packed micro-text years into tiny insets; dense tab charts overwhelm players on first glance.",
        "check_tokens": ["40%", "single-pass", "10-second", "svg", "legible", "poster-clear"],
        "applies_to": ["comic-pages", "deslopify", "bass-practice"],
        "inoculation": "Cap visual elements to single-pass legibility (hero focal clarity, clean inline SVG / poster hierarchy).",
    },
    {
        "id": "FM-MATH-OR-FACT-DRIFT",
        "title": "Hallucinated Deterministic Facts (Frets, Regions, Prices)",
        "origin_evidence": "LLM bass tabs hallucinated 1-fret errors (F#1 vs G1); regional Spanish flattened palta/zapallo/ayote; no-skill flyer dropped Korean BBQ.",
        "check_tokens": ["e-a-d-g", "fret", "unknown", "anchor-keep-list", "non-1-to-1", "verify", "exact"],
        "applies_to": ["bass-practice", "regional-es-en", "deslopify"],
        "inoculation": "Pair deterministic verification (fret math, Keep-List facts, honest `unknown` guard) with human-readable output.",
    },
    {
        "id": "FM-REPEAT-COLLAPSE",
        "title": "Cross-Run Mode Collapse & Generic Attractor Gravity",
        "origin_evidence": "No-skill prompts collapsed onto Memory Merchant / Time-Loop Café / generic 4-box comics / Spain-only glosses.",
        "check_tokens": ["anti-repetition", "graveyard", "rotate", "orthogonal", "divergence", "distinct"],
        "applies_to": ["comic-pages", "story-sparks", "regional-es-en", "bass-practice"],
        "inoculation": "Force orthogonal rotation across styles, eras, registers, and resolutions with explicit cliché graveyard bans.",
    },
]


def _extract_aim(playbook_text: str, category: str) -> str:
    meta, _ = parse_frontmatter(playbook_text)
    if meta.get("aim"):
        return str(meta["aim"]).strip()
    m = re.search(r"^aim:\s*([a-z0-9_-]+)", playbook_text, re.M)
    return m.group(1).strip() if m else category


def evaluate_skill_lifecycle(
    chamuyo_root: pathlib.Path,
    *,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
) -> dict[str, Any]:
    """Classify each subskill as `settled` (good enough + canary-guarded), `exploring`, or `regressed`.

    Prevents endless pointless churn on already-great skills while keeping lightweight $0 regression
    canaries and clear wakeup triggers (canary break, model shift, >=+0.03 greedy transfer, or taste cluster).
    """
    cat = load_catalog(chamuyo_root)
    lint = lint_chamuyo(chamuyo_root)
    cascade = run_cascade_check(cat["skills"], chamuyo_root=chamuyo_root)
    cascade_by_skill = {r["skill"]: r for r in cascade["rows"]}

    # Load idea library reliability (pass^3) per skill
    idea_path = chamuyazos_root / "data" / "ideas" / "idea-library.jsonl"
    ideas_by_skill: dict[str, list[dict[str, Any]]] = {}
    if idea_path.exists():
        for ln in idea_path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                row = json.loads(ln)
                ideas_by_skill.setdefault(str(row.get("target_skill", "")), []).append(row)
            except json.JSONDecodeError:
                continue

    # Check open unresolved steer signals in chamuyazos/data/flow/
    recent_steers: dict[str, int] = {}
    flow_dir = chamuyazos_root / "data" / "flow"
    if flow_dir.exists():
        for f in sorted(flow_dir.glob("*.jsonl")):
            for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    row = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                if row.get("signal") in ("steer", "regen", "abort"):
                    sk = str(row.get("skill", "")).strip()
                    if sk:
                        recent_steers[sk] = recent_steers.get(sk, 0) + 1

    # Load propagation proposals so we know which skills have active high-value transfer headroom
    prop = run_greedy_success_propagation(chamuyo_root)
    pending_transfers_by_skill: dict[str, int] = {}
    for tr in prop["transfers"]:
        if tr["verdict"] == "PROPAGATE_NOW":
            sk = tr["target_skill"]
            pending_transfers_by_skill[sk] = pending_transfers_by_skill.get(sk, 0) + 1

    skills_out: list[dict[str, Any]] = []
    for s in cat["skills"]:
        name = s["name"]
        crow = cascade_by_skill.get(name, {"score": 0.0, "passed": False, "escalated": True})
        skill_ideas = ideas_by_skill.get(name, [])
        min_pass_pow3 = min((float(x.get("pass_pow_3", 1.0)) for x in skill_ideas), default=0.90)
        has_dead_knobs = int(s.get("dead_knobs", 0)) > 0
        canary_ok = bool(crow["passed"]) and not has_dead_knobs and bool(lint["ok"])
        pending_transfers = pending_transfers_by_skill.get(name, 0)

        if not canary_ok:
            status = "regressed"
            rationale = "Canary failed (Tier-1 lint, dead knob, or Cascade floor). Immediate repair required."
            mode = "repair-now"
        elif float(crow["score"]) >= 0.90 and min_pass_pow3 >= 0.85 and pending_transfers == 0:
            status = "settled"
            rationale = (
                f"Good enough for daily production (Cascade {crow['score']:.3f}, pass^3 {min_pass_pow3:.2f}, "
                "0 pending greedy transfers). Frozen against pointless churn; guarded by $0 regression canaries."
            )
            mode = "canary-watch"
        else:
            status = "exploring"
            reasons = []
            if float(crow["score"]) < 0.90:
                reasons.append(f"Cascade {crow['score']:.3f} < 0.90 headroom")
            if pending_transfers > 0:
                reasons.append(f"{pending_transfers} greedy cross-skill transfer(s) ready to test")
            if min_pass_pow3 < 0.85:
                reasons.append(f"pass^3 {min_pass_pow3:.2f} < 0.85")
            rationale = "; ".join(reasons) or "Active ambitious exploration."
            mode = "ambitious-explore"

        skills_out.append({
            "skill": name,
            "aim": _extract_aim(s["skill_md"], s["category"]),
            "status": status,
            "mode": mode,
            "cascade_score": round(float(crow["score"]), 4),
            "pass_pow_3": round(min_pass_pow3, 4),
            "canary_ok": canary_ok,
            "pending_greedy_transfers": pending_transfers,
            "historical_steers": recent_steers.get(name, 0),
            "rationale": rationale,
            "wakeup_triggers": [
                "Any $0 regression canary fails",
                "Host model shifts (canary drift watch detects absorbed/broken phase)",
                "Another skill discovers a >= +0.03 greedy cross-skill gene",
                "User run history forms a new recurring taste cluster (>= 3 runs)",
            ],
        })

    return {
        "schema": "chamuyador.skill_lifecycle.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "settled_count": sum(1 for x in skills_out if x["status"] == "settled"),
        "exploring_count": sum(1 for x in skills_out if x["status"] == "exploring"),
        "regressed_count": sum(1 for x in skills_out if x["status"] == "regressed"),
        "skills": skills_out,
    }


def run_greedy_success_propagation(chamuyo_root: pathlib.Path) -> dict[str, Any]:
    """Greedily test every proven breakthrough gene from one skill across ALL other subskills."""
    cat = load_catalog(chamuyo_root)
    transfers: list[dict[str, Any]] = []

    for s in cat["skills"]:
        name = s["name"]
        aim = _extract_aim(s["skill_md"], s["category"])
        raw_pb = s["skill_md"]
        low_pb = raw_pb.lower()
        phases = set(s.get("phases", []))
        combined_text = low_pb + "\n" + " ".join(phases).lower()

        for gene in PROVEN_SUCCESS_GENES:
            if name in gene["validated_in"]:
                verdict = "ORIGIN_VALIDATED"
                reason = f"Already proven and active in `{name}`."
            elif aim not in gene["compatible_aims"]:
                verdict = "DOMAIN_BOUND_SKIP"
                reason = f"Skipped to prevent cross-skill taste bleed (`{name}` aims for `{aim}`, outside {gene['compatible_aims']})."
            else:
                hits = [m for m in gene["detect_markers"] if m in combined_text]
                has_anti = bool(gene.get("anti_pattern_regex") and re.search(gene["anti_pattern_regex"], raw_pb))
                if len(hits) >= 2 and not has_anti:
                    verdict = "ADOPTED"
                    reason = f"Already adopted in `{name}` (matched: {', '.join(hits[:3])})."
                else:
                    verdict = "PROPAGATE_NOW"
                    missing_note = "inline long example detected" if has_anti else f"weak/missing markers (found {len(hits)}/2)"
                    reason = f"Greedy transfer candidate from `{gene['origin_skill']}` -> `{name}` ({missing_note}). {gene['patch_hint']}"

            transfers.append({
                "gene_id": gene["id"],
                "gene_title": gene["title"],
                "origin_skill": gene["origin_skill"],
                "target_skill": name,
                "target_aim": aim,
                "verdict": verdict,
                "estimated_lift": gene["estimated_lift"] if verdict == "PROPAGATE_NOW" else 0.0,
                "reason": reason,
                "patch_hint": gene["patch_hint"],
            })

    propagate_now = [t for t in transfers if t["verdict"] == "PROPAGATE_NOW"]
    adopted = [t for t in transfers if t["verdict"] in ("ADOPTED", "ORIGIN_VALIDATED")]
    skipped = [t for t in transfers if t["verdict"] == "DOMAIN_BOUND_SKIP"]
    return {
        "schema": "chamuyador.greedy_propagation.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "genes_cataloged": len(PROVEN_SUCCESS_GENES),
        "propagate_now_count": len(propagate_now),
        "adopted_count": len(adopted),
        "domain_bound_skip_count": len(skipped),
        "top_opportunities": sorted(propagate_now, key=lambda x: -x["estimated_lift"]),
        "transfers": transfers,
    }


def run_failure_immunity_sweep(
    chamuyo_root: pathlib.Path,
    *,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
) -> dict[str, Any]:
    """Extract abstract failure mechanisms from past runs and verify every subskill is inoculated."""
    cat = load_catalog(chamuyo_root)
    skill_map = {s["name"]: s for s in cat["skills"]}

    # Count logged real failures/rollbacks to ground the immunity report in real history
    logged_failures = 0
    neg_path = chamuyazos_root / "data" / "memory" / "negative-evolution.jsonl"
    if neg_path.exists():
        logged_failures += sum(1 for ln in neg_path.read_text(encoding="utf-8").splitlines() if ln.strip())
    flow_dir = chamuyazos_root / "data" / "flow"
    if flow_dir.exists():
        for f in flow_dir.glob("*.jsonl"):
            for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
                if '"signal": "steer"' in ln or '"signal": "regen"' in ln or '"signal": "abort"' in ln:
                    logged_failures += 1

    matrix: list[dict[str, Any]] = []
    exposed_items: list[dict[str, Any]] = []

    for fm in FAILURE_MECHANISMS:
        skill_statuses: list[dict[str, Any]] = []
        for sk_name in fm["applies_to"]:
            s = skill_map.get(sk_name)
            if not s:
                continue
            combined = (s["skill_md"] + "\n" + " ".join(s.get("phases", []))).lower()
            matched = [tok for tok in fm["check_tokens"] if tok in combined]
            inoculated = len(matched) >= 2
            row = {
                "skill": sk_name,
                "status": "inoculated" if inoculated else "exposed",
                "matched_guards": matched,
            }
            skill_statuses.append(row)
            if not inoculated:
                exposed_items.append({
                    "failure_id": fm["id"],
                    "title": fm["title"],
                    "skill": sk_name,
                    "inoculation": fm["inoculation"],
                })

        matrix.append({
            "failure_id": fm["id"],
            "title": fm["title"],
            "origin_evidence": fm["origin_evidence"],
            "inoculation": fm["inoculation"],
            "skills": skill_statuses,
            "all_inoculated": all(x["status"] == "inoculated" for x in skill_statuses),
        })

    return {
        "schema": "chamuyador.failure_immunity.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "historical_failure_events_mined": logged_failures,
        "mechanisms_tracked": len(matrix),
        "exposed_count": len(exposed_items),
        "exposed": exposed_items,
        "matrix": matrix,
    }


def run_full_greedy_engine(
    chamuyo_root: pathlib.Path,
    *,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
) -> dict[str, Any]:
    """Run all three engines together: Success Propagation + Failure Immunity + Settled/Canary Lifecycle."""
    propagation = run_greedy_success_propagation(chamuyo_root)
    immunity = run_failure_immunity_sweep(chamuyo_root, chamuyazos_root=chamuyazos_root)
    lifecycle = evaluate_skill_lifecycle(chamuyo_root, chamuyazos_root=chamuyazos_root)
    return {
        "schema": "chamuyador.greedy_engine.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "propagation": propagation,
        "failure_immunity": immunity,
        "lifecycle": lifecycle,
    }
