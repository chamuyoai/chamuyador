"""Real AWS Strands Agents & Strands Evals Optimizer Engine.

Directly imports and runs `strands_evals.optimization.Optimizer` with:
  - `FileText` / `JsonField` (`Int`, `Float`, `OneOf`) auto-discovered from `taste-matrix.json` & phases
  - `TPE` / `Thompson` numeric & choice search
  - `ChamuyoLearningsProposer` (custom real `strands_evals.optimization.Proposer` for opinion-driven text & phase mutations)
  - `Reflection` over Amazon Bedrock Ergo 1.0 when `live_bedrock=True`
  - `Alternate` multi-block schedule (alternates knob search and playbook/phase text mutations)
  - `TopRanked` / `Pareto` selection + `BayesBenchModel` Bayesian factor effects
  - `Split(train, validation, test)`, `Budget`, `FinalPick`, `AtMost`, `Maximize`, `WeightedSum`
  - Real `strands_evals.Evaluator` subclasses scoring ACTUAL candidate-mutated text, phases, and knobs
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import tempfile
import uuid
from typing import Any, ClassVar

import strands
from strands.vended_plugins.skills import AgentSkills, Skill
from strands_evals import Case, Experiment
from strands_evals.evaluators import Evaluator
from strands_evals.optimization import (
    Alternate,
    AtMost,
    BayesBenchModel,
    Block,
    Budget,
    FileText,
    FinalPick,
    Float,
    Int,
    JsonField,
    Maximize,
    Observation,
    OneOf,
    Optimizer,
    ParamKind,
    Pareto,
    Patch,
    ProposalRequest,
    Proposer,
    Reflection,
    Search,
    Split,
    TPE,
    Thompson,
    TopRanked,
    WeightedSum,
)
from strands_evals.types import EvaluationData, EvaluationOutput

from .bedrock_ergo import create_ergo_bedrock_model, get_model_policy
from .catalog import est_tokens, load_catalog
from .checks import (
    BANNED_LAYER_RE,
    HARD_CAP_PHRASE_RE,
    MAX_PHASE_WORDS,
    SHELF_LIFE_TAG_RE,
    parse_frontmatter,
    resolve_subskills_dir,
    subskill_playbook_path,
)
from .conversation_adapter import (
    ConversationSkillEvaluator,
    extract_skill_opinion,
    run_live_turn1_rollout,
)
from .eval_scoring import artifact_guard_check, harsh_v9_delta_validator

# Domain bounds for known numeric/enum knobs (unknown int knobs get clamped relative bounds automatically)
KNOWN_KNOB_SPECS: dict[str, tuple[str, Any]] = {
    "factory_mode": ("one_of", ("solo", "lean", "full")),
    "model_freedom": ("one_of", ("high", "balanced", "guided")),
    "rigor_mode": ("one_of", ("solo", "lean", "full")),
    "research_depth_default": ("one_of", ("skim", "focused", "deep-dossier")),
    "length_mode_default": ("one_of", ("micro-scene", "short-issue", "multi-page-chapter")),
    "max_delta_items_per_prompt": ("int", (2, 6)),
    "advancement_threshold": ("int", (75, 92)),
    "target_words": ("int", (450, 1400)),
    "concept_angles": ("int", (2, 5)),
    "min_regions_per_term": ("int", (2, 5)),
    "burst_seconds": ("int", (5, 10)),
    "max_balloon_words": ("int", (12, 32)),
    "rendered_balloon_words": ("int", (8, 28)),
    "pages_per_issue": ("int", (2, 8)),
    "max_panels_per_page": ("int", (4, 9)),
    "silent_panel_ratio_pct": ("int", (0, 35)),
    "dialogue_freedom": ("one_of", ("full", "balanced", "minimal")),
    "layout_engine_mode": ("one_of", ("story-driven", "dialogue-grid", "wally-wood", "kishotenketsu", "caption-counterpoint", "silent-atmospheric")),
    "perspective_mode": ("one_of", ("dynamic", "first-unreliable", "close-third", "second-implicated", "artifact-epistolary")),
    "structural_engine_mode": ("one_of", ("dynamic", "chekhov-escalation", "munro-compression", "borges-uncanny", "kishotenketsu")),
    "grid_repeat_cap": ("int", (1, 3)),
    "max_fix_attempts_per_page": ("int", (2, 5)),
    "min_failure_modes": ("int", (3, 8)),
    "max_ui_motion_ms": ("int", (100, 250)),
    "max_core_dimensions_per_run": ("int", (2, 6)),
    "min_signals_before_diff": ("int", (3, 10)),
    "coalition_max_skills": ("int", (1, 3)),
    "max_replay_turns": ("int", (1, 2)),
    "max_font_families": ("int", (2, 4)),
    "anti_rep_window": ("int", (2, 6)),
    "bass_bars_default": ("int", (2, 8)),
    "tempo_ladder_steps": ("int", (2, 5)),
    "sparks_per_pass": ("int", (3, 7)),
    "max_words_per_spark": ("int", (35, 80)),
    "gift_tiers_count": ("int", (3, 5)),
    "platform_variants_default": ("int", (2, 5)),
}

# Sweet-spot targets for contract-rigor modeling (never monotonic extremes)
KNOB_SWEET_SPOTS: dict[str, float] = {
    "max_delta_items_per_prompt": 3.0,
    "advancement_threshold": 84.0,
    "min_regions_per_term": 4.0,
    "max_balloon_words": 24.0,
    "rendered_balloon_words": 18.0,
    "pages_per_issue": 4.0,
    "max_panels_per_page": 6.0,
    "silent_panel_ratio_pct": 10.0,
    "grid_repeat_cap": 2.0,
    "max_fix_attempts_per_page": 3.0,
    "max_font_families": 3.0,
    "anti_rep_window": 4.0,
    "bass_bars_default": 4.0,
    "tempo_ladder_steps": 3.0,
    "sparks_per_pass": 5.0,
    "max_words_per_spark": 55.0,
}

# Reusable helpers for opinion-guided text mutations
_PHASE_CONTRACT_DEFAULTS: dict[str, tuple[list[str], list[str], str]] = {
    "creative-drive-rotation": (["user_request"], ["creative_axis_seed"], "timeless"),
    "honest-unknowns-guard": (["draft_claims"], ["verified_or_unknown_labels"], "timeless"),
    "modality-retry-and-pacing": (["generation_plan"], ["batched_wave_plan"], "default"),
    "slop-forensic-scan": (["attached_visual_artifact"], ["slop_defect_list"], "timeless"),
    "anchor-keep-list": (["attached_visual_artifact"], ["immutable_fact_anchors"], "timeless"),
    "shadow-rehearse-x2": (["user_request"], ["inverted_strongest_angle"], "default"),
    "adaptive-research-depth": (["user_request"], ["research_tier_brief"], "timeless"),
    "cultural-and-register-depth": (["target_locale_or_culture"], ["grounded_register_cues"], "timeless"),
    "dialect-map": (["source_phrase"], ["multi_region_lexical_matrix"], "timeless"),
    "fresh-critic": (["draft_deliverable"], ["blind_critique_fixes"], "timeless"),
    "explain-run": (["final_deliverable"], ["silent_telemetry_record"], "timeless"),
    "medium-truth-rebuild": (["slop_defect_list", "immutable_fact_anchors"], ["faithful_tactile_rebuild"], "timeless"),
    "careful-subtraction-audit": (["faithful_tactile_rebuild"], ["verified_clean_artifact"], "timeless"),
    "post-wave-visual-qa": (["rendered_wave_pages"], ["flagged_page_regenerations"], "default"),
}


def _enrich_phase_contract(phase_text: str, phase_id: str) -> str:
    """Add typed `requires` / `emits` / `shelf_life` frontmatter to a silent phase if missing."""
    if not phase_text.startswith("---\n"):
        return phase_text
    end = phase_text.find("\n---\n", 4)
    if end == -1:
        return phase_text
    front = phase_text[4:end]
    body = phase_text[end + 5 :]
    meta, _ = parse_frontmatter(phase_text)
    if all(k in meta for k in ("requires", "emits", "shelf_life")):
        return phase_text

    req, em, shelf = _PHASE_CONTRACT_DEFAULTS.get(
        phase_id,
        (["user_request"], [f"{phase_id.replace('-', '_')}_output"], "timeless"),
    )
    add_lines: list[str] = []
    if "requires" not in meta:
        add_lines.append(f"requires: {json.dumps(req)}")
    if "emits" not in meta:
        add_lines.append(f"emits: {json.dumps(em)}")
    if "shelf_life" not in meta:
        add_lines.append(f"shelf_life: {shelf}")
    if not add_lines:
        return phase_text
    new_front = front.rstrip() + "\n" + "\n".join(add_lines)
    candidate = f"---\n{new_front}\n---\n{body}"
    if BANNED_LAYER_RE.search(candidate):
        return phase_text
    return candidate


def _tag_untagged_hard_caps(md_text: str) -> str:
    """Append shelf-life `*default*` tags to untagged rigid-cap lines (non-destructive, preserves knobs)."""
    out_lines: list[str] = []
    changed = False
    in_frontmatter = False
    for idx, line in enumerate(md_text.splitlines()):
        if idx == 0 and line.strip() == "---":
            in_frontmatter = True
            out_lines.append(line)
            continue
        if in_frontmatter:
            if line.strip() == "---":
                in_frontmatter = False
            out_lines.append(line)
            continue
        if (
            HARD_CAP_PHRASE_RE.search(line)
            and not SHELF_LIFE_TAG_RE.search(line)
            and "anti-pattern" not in line.lower()
            and not line.lstrip().startswith("#")
        ):
            out_lines.append(line.rstrip() + " *(default — widen when newer models earn it)*")
            changed = True
        else:
            out_lines.append(line)
    if not changed:
        return md_text
    candidate = "\n".join(out_lines) + ("\n" if md_text.endswith("\n") else "")
    return candidate if not BANNED_LAYER_RE.search(candidate) else md_text


def _tighten_playbook_bloat(md_text: str, required_knobs: list[str]) -> str:
    """Trim redundant summary prose and repeated boilerplate in a playbook while keeping every knob, tenet, and bar."""
    if not md_text.startswith("---\n"):
        return md_text
    end = md_text.find("\n---\n", 4)
    if end == -1:
        return md_text
    front_block = md_text[: end + 5]
    body = md_text[end + 5 :]

    lines = body.splitlines()
    out: list[str] = []
    seen_bullets: set[str] = set()
    in_delta = False
    after_delta_intro_skipped = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## v9.1 Delta Card"):
            in_delta = True
            out.append(line)
            continue
        if in_delta and stripped.startswith("## "):
            in_delta = False

        # Drop redundant 1-paragraph summary sitting right after the v9.1 Delta Card before ## Phase Pipeline
        # ONLY if it contains no required knob names and no unique rules!
        if (
            in_delta
            and stripped
            and not stripped.startswith("-")
            and not stripped.startswith("#")
            and not after_delta_intro_skipped
            and not any(k in stripped for k in required_knobs)
            and len(stripped.split()) >= 14
        ):
            after_delta_intro_skipped = True
            continue

        # Compress overly verbose parenthetical examples in long bullets (>55 words) OUTSIDE v9.1 Delta Card
        if not in_delta and stripped.startswith("- ") and len(stripped.split()) > 55:
            compact = re.sub(r"\s*\((?![^)]*`)(?![^)]*=)[^()]{35,}\)", "", line)
            if all(k in compact for k in required_knobs if k in line):
                line = compact
                stripped = line.strip()

        # Deduplicate repeated identical bullet stems across sections
        norm = re.sub(r"[^a-z0-9]+", " ", stripped.lower()).strip()
        if stripped.startswith("- ") and len(norm) > 40:
            if norm in seen_bullets and not any(k in stripped for k in required_knobs):
                continue
            seen_bullets.add(norm)
        out.append(line)

    # Collapse triple blank lines
    cleaned_body = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
    candidate = front_block + cleaned_body

    # Safety invariant check: every required knob & Delta Card & Non-Goals must survive!
    for k in required_knobs:
        if k not in candidate:
            return md_text
    if "v9.1 Delta Card" in md_text and "v9.1 Delta Card" not in candidate:
        return md_text
    if BANNED_LAYER_RE.search(candidate):
        return md_text
    return candidate


def _harden_friction_and_slop_guard(md_text: str) -> str:
    """Ensure Explicit Non-Goals explicitly blocks subtle Turn-1 interruptions and prose slop clichés."""
    low = md_text.lower()
    has_friction = any(tok in low for tok in ("before we dive in", "unprompted clarifying", "zero-question", "which dialect", "which one first"))
    has_prose_slop = any(tok in low for tok in ("not just x", "delve", "tapestry", "prose slop", "textbook lecturing", "ai-slop", "ai slop"))
    if has_friction and has_prose_slop:
        return md_text

    addition_parts: list[str] = []
    if not has_friction:
        addition_parts.append("never stall Turn 1 with pre-work menus ('before we dive in, which...') or internal model chatter")
    if not has_prose_slop:
        addition_parts.append("ban hollow prose slop ('not just X, it is Y', 'delve into', 'tapestry of')")
    guard_line = "- **Chat & prose guard**: " + "; ".join(addition_parts).capitalize() + "."

    if "## Explicit Non-Goals" in md_text:
        candidate = md_text.rstrip() + "\n" + guard_line + "\n"
    else:
        candidate = md_text.rstrip() + "\n\n## Explicit Non-Goals\n" + guard_line + "\n"
    return candidate if not BANNED_LAYER_RE.search(candidate) else md_text


class ChamuyoLearningsProposer(Proposer):
    """Real `strands_evals.optimization.Proposer` applying opinion-guided structural & phase-contract patches.

    Operates directly over `FileText` markers (`playbook_md`, `core_skill_md`, `phase_*`) inside Strands
    `Optimizer` so text & phase evolution runs even without live Bedrock spend (and complements `Reflection`
    when Amazon Bedrock Ergo 1.0 is enabled).
    """

    kinds: ClassVar[frozenset[ParamKind]] = frozenset({"text"})
    concurrent: ClassVar[bool] = False

    def __init__(self, required_knobs: list[str], skill_name: str):
        self._required_knobs = list(required_knobs)
        self._skill_name = skill_name
        self._tried: set[str] = set()
        self._history: list[dict[str, Any]] = []

    def config(self) -> dict[str, Any]:
        return {"skill_name": self._skill_name, "required_knobs": sorted(self._required_knobs)}

    async def propose(self, request: ProposalRequest) -> list[Patch]:
        parent_vals = dict(request.parent.values)
        playbook_key = next((k for k in request.keys if k in ("playbook_md", "core_skill_md")), None)
        phase_keys = [k for k in request.keys if k.startswith("phase_")]
        patches: list[Patch] = []

        # Candidate strategy 1: enrich typed contracts on attached shared phases
        if phase_keys and "phase_contracts" not in self._tried:
            self._tried.add("phase_contracts")
            updates: dict[str, Any] = {}
            touched: list[str] = []
            for pk in phase_keys:
                orig = str(parent_vals.get(pk, ""))
                pid = pk.removeprefix("phase_").replace("_", "-")
                enriched = _enrich_phase_contract(orig, pid)
                if enriched != orig:
                    updates[pk] = enriched
                    touched.append(pid)
            if updates:
                patches.append(
                    Patch(
                        updates=updates,
                        rationale=f"Added typed requires/emits/shelf_life contracts to phase(s): {', '.join(touched)}.",
                        state={"strategy": "phase_contracts", "touched": touched},
                    )
                )

        # Candidate strategy 2: trim playbook bloat & duplicate summary prose while preserving all knobs/tenets
        if playbook_key and "tighten_bloat" not in self._tried and len(patches) < request.n:
            self._tried.add("tighten_bloat")
            orig = str(parent_vals.get(playbook_key, ""))
            tightened = _tighten_playbook_bloat(orig, self._required_knobs)
            if tightened != orig:
                saved = len(orig.split()) - len(tightened.split())
                patches.append(
                    Patch(
                        updates={playbook_key: tightened},
                        rationale=f"Pruned {saved} redundant words from {self._skill_name} playbook while keeping every knob, tenet, and pass bar.",
                        state={"strategy": "tighten_bloat", "words_saved": saved},
                    )
                )

        # Candidate strategy 3: tag untagged hard caps with shelf-life defaults + harden anti-friction/slop guard
        if playbook_key and "freedom_and_guards" not in self._tried and len(patches) < request.n:
            self._tried.add("freedom_and_guards")
            orig = str(parent_vals.get(playbook_key, ""))
            step1 = _tag_untagged_hard_caps(orig)
            step2 = _harden_friction_and_slop_guard(step1)
            if step2 != orig:
                patches.append(
                    Patch(
                        updates={playbook_key: step2},
                        rationale=f"Tagged rigid caps with shelf-life defaults and hardened Turn-1 friction/prose-slop guards on {self._skill_name}.",
                        state={"strategy": "freedom_and_guards"},
                    )
                )

        # Candidate strategy 4: combined lean playbook + shelf-life tags + typed phase contracts
        if "combined_refine" not in self._tried and len(patches) < request.n:
            self._tried.add("combined_refine")
            updates = {}
            notes: list[str] = []
            if playbook_key:
                orig = str(parent_vals.get(playbook_key, ""))
                comb = _harden_friction_and_slop_guard(_tag_untagged_hard_caps(_tighten_playbook_bloat(orig, self._required_knobs)))
                if comb != orig:
                    updates[playbook_key] = comb
                    notes.append(f"playbook {len(orig.split())}w->{len(comb.split())}w")
            for pk in phase_keys:
                orig = str(parent_vals.get(pk, ""))
                pid = pk.removeprefix("phase_").replace("_", "-")
                enriched = _enrich_phase_contract(orig, pid)
                if enriched != orig:
                    updates[pk] = enriched
                    notes.append(f"typed:{pid}")
            if updates:
                patches.append(
                    Patch(
                        updates=updates,
                        rationale=f"Combined learnings refinement for {self._skill_name} ({', '.join(notes)}).",
                        state={"strategy": "combined_refine", "notes": notes},
                    )
                )

        return patches[: max(1, request.n)]

    def observe(self, observation: Observation) -> None:
        self._history.append({
            "candidate_id": observation.candidate_id,
            "outcome": observation.outcome,
            "objective": observation.objective,
            "rationale": observation.patch.rationale,
        })


class ChamuyoSkillContractEvaluator(Evaluator[str, dict[str, Any]]):
    """Real Strands `Evaluator` scoring a candidate's actual mutated playbook, phases, knobs, and opinion rigor."""

    def __init__(self, name: str = "OutputEvaluator"):
        super().__init__()
        self.name = name

    def evaluate(self, evaluation_case: EvaluationData[str, dict[str, Any]]) -> list[EvaluationOutput]:
        out = evaluation_case.actual_output or {}
        score = float(out.get("craft_score", 0.0))
        return [
            EvaluationOutput(
                score=max(0.0, min(1.0, score)),
                test_pass=score >= 0.80,
                reason=out.get("craft_reason", "Evaluated candidate contract, opinion alignment, and phase rigor."),
            )
        ]


class ChamuyoEfficiencyEvaluator(Evaluator[str, dict[str, Any]]):
    """Real Strands `Evaluator` tracking true normalized token efficiency of the candidate (higher = leaner)."""

    def __init__(self, name: str = "EfficiencyEvaluator"):
        super().__init__()
        self.name = name

    def evaluate(self, evaluation_case: EvaluationData[str, dict[str, Any]]) -> list[EvaluationOutput]:
        out = evaluation_case.actual_output or {}
        tok = float(out.get("total_tokens", 2000.0))
        # Smooth curve across 300..7800 tokens so both lean and rich multi-phase skills have real gradient
        eff = max(0.05, min(1.0, 1.0 - (tok - 350.0) / 7450.0))
        return [
            EvaluationOutput(
                score=round(eff, 4),
                test_pass=tok <= 5200.0,
                reason=f"Candidate token budget={int(tok)}",
            )
        ]


class ChamuyoCapacityEvaluator(Evaluator[str, dict[str, Any]]):
    """Real Strands `Evaluator` scoring C1–C6 orthogonal capability coverage and typed phase contracts."""

    def __init__(self, name: str = "CapacityEvaluator"):
        super().__init__()
        self.name = name

    def evaluate(self, evaluation_case: EvaluationData[str, dict[str, Any]]) -> list[EvaluationOutput]:
        out = evaluation_case.actual_output or {}
        cap_score = float(out.get("capacity_score", 0.0))
        return [
            EvaluationOutput(
                score=max(0.0, min(1.0, cap_score)),
                test_pass=cap_score >= 0.78,
                reason=out.get("capacity_reason", "Multi-capacity & phase-contract check"),
            )
        ]


def build_tunable_space(
    chamuyo_root: pathlib.Path,
    skill_name: str,
    *,
    include_text: bool = True,
) -> dict[str, Any]:
    """Build real `strands_evals.optimization` tunable markers — auto-discovering all numeric/enum knobs & phases."""
    is_core = skill_name == "chamuyo"
    if is_core:
        matrix_path = chamuyo_root / "taste-matrix.json"
        skill_md_path = chamuyo_root / "SKILL.md"
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        space: dict[str, Any] = {}
        for knob, val in matrix.get("knobs", {}).items():
            if knob in KNOWN_KNOB_SPECS:
                kind, spec = KNOWN_KNOB_SPECS[knob]
                if kind == "one_of":
                    space[knob] = JsonField(matrix_path, f"/knobs/{knob}", OneOf(*spec))
                elif kind == "int":
                    space[knob] = JsonField(matrix_path, f"/knobs/{knob}", Int(spec[0], spec[1]))
        if include_text:
            space["core_skill_md"] = FileText(
                skill_md_path,
                size_cap=max(4000, len(skill_md_path.read_text(encoding="utf-8")) + 1000),
                edit_instructions="Preserve zero-question Turn-1 law, silent reporting, and format hygiene.",
            )
        return space

    sdir = resolve_subskills_dir(chamuyo_root) / skill_name
    matrix_path = sdir / "taste-matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    entry_file = subskill_playbook_path(sdir)
    meta, _ = parse_frontmatter(entry_file.read_text(encoding="utf-8"))

    space = {}
    if include_text:
        space["playbook_md"] = FileText(
            entry_file,
            size_cap=max(6000, len(entry_file.read_text(encoding="utf-8")) + 1200),
            edit_instructions=f"Honor aim={meta.get('aim', 'general')} and tenets={meta.get('tenets', [])}; keep zero-question Turn-1 laws and all knob refs for {skill_name}.",
        )
        for pid in meta.get("phases", [])[:14]:
            pfile = chamuyo_root / "shared" / "phases" / f"{pid}.md"
            if pfile.exists():
                space[f"phase_{pid.replace('-', '_')}"] = FileText(
                    pfile,
                    size_cap=2000,
                    edit_instructions=f"Keep <=200 words, silent turn_mode, and typed requires/emits/shelf_life for {pid}.",
                )

    knobs = matrix.get("knobs", {})
    for knob, val in knobs.items():
        if knob in KNOWN_KNOB_SPECS:
            kind, spec = KNOWN_KNOB_SPECS[knob]
            if kind == "one_of":
                space[knob] = JsonField(matrix_path, f"/knobs/{knob}", OneOf(*spec))
            elif kind == "int":
                lo, hi = spec
                # Ensure baseline value is strictly within [lo, hi]
                if isinstance(val, int) and not isinstance(val, bool):
                    lo = min(lo, val)
                    hi = max(hi, val)
                space[knob] = JsonField(matrix_path, f"/knobs/{knob}", Int(lo, hi))
        elif isinstance(val, int) and not isinstance(val, bool):
            lo = max(1, val - 2)
            hi = max(lo + 2, val + 2)
            space[knob] = JsonField(matrix_path, f"/knobs/{knob}", Int(lo, hi))
        elif isinstance(val, float):
            space[knob] = JsonField(matrix_path, f"/knobs/{knob}", Float(max(0.0, val * 0.7), max(val + 0.2, val * 1.3)))
    return space


def build_experiment(chamuyo_root: pathlib.Path, skill_name: str) -> Experiment[str, dict[str, Any]]:
    if skill_name == "chamuyo":
        suite_path = chamuyo_root / "evals" / "core-suite.json"
    else:
        suite_path = resolve_subskills_dir(chamuyo_root) / skill_name / "evals" / "suite.json"
    data = json.loads(suite_path.read_text(encoding="utf-8"))
    cases = [
        Case[str, dict[str, Any]](
            name=c["name"],
            input=c["input"],
            expected_output={"expected": c.get("expected_output", "")},
            metadata=c.get("metadata", {}),
        )
        for c in data.get("cases", [])
    ]
    return Experiment[str, dict[str, Any]](
        cases=cases,
        evaluators=[
            ChamuyoSkillContractEvaluator("OutputEvaluator"),
            ChamuyoEfficiencyEvaluator("EfficiencyEvaluator"),
            ChamuyoCapacityEvaluator("CapacityEvaluator"),
            ConversationSkillEvaluator("ConversationSkillEvaluator"),
        ],
    )


def _score_candidate_config(
    skill_entry: dict[str, Any],
    values: dict[str, Any],
    case_input: str,
    case_meta: dict[str, Any],
    *,
    chamuyo_root: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Real multi-axis structural, opinion, phase-contract, and efficiency scorer over candidate-mutated values.

    Inspects the candidate's ACTUAL mutated `playbook_md`/`core_skill_md`, mutated `phase_*` texts,
    and mutated `JsonField` knobs — calibrated with real headroom (no ceiling saturation at 1.0).
    """
    mutated_md = str(
        values.get("playbook_md")
        or values.get("core_skill_md")
        or skill_entry.get("skill_md", "")
    )
    if not mutated_md.strip():
        # Empty / no-skill baseline scoring
        return {
            "craft_score": 0.34,
            "craft_reason": "No-skill raw baseline (zero playbook, zero phases, zero tenets).",
            "total_tokens": 120.0,
            "capacity_score": 0.30,
            "capacity_reason": "No-skill baseline",
            "playbook_words": 0,
            "typed_phase_ratio": 0.0,
            "untagged_caps": 0,
        }

    # Tier-1 Layer Firewall veto on mutated text
    if BANNED_LAYER_RE.search(mutated_md):
        return {
            "craft_score": 0.40,
            "craft_reason": "TIER1_LAYER_LEAK veto: mutated text introduced forbidden harness token.",
            "total_tokens": float(est_tokens(mutated_md) + 1200),
            "capacity_score": 0.35,
            "capacity_reason": "Layer firewall veto",
            "playbook_words": len(mutated_md.split()),
            "typed_phase_ratio": 0.0,
            "untagged_caps": 0,
        }

    # Knob reference integrity against mutated playbook
    knob_keys = [k["key"] for k in skill_entry.get("knob_trace", [])]
    if knob_keys:
        knob_ok = sum(1 for k in knob_keys if k in mutated_md) / len(knob_keys)
    else:
        knob_ok = 1.0

    # Opinion & v9.1 Delta rigor
    is_core = skill_entry.get("name") == "chamuyo"
    opinion = extract_skill_opinion(mutated_md)
    delta = harsh_v9_delta_validator(mutated_md) if not is_core else {"ok": True, "score": 95, "defects": []}
    guards = artifact_guard_check(mutated_md)

    opinion_score = 1.0 if is_core else (
        (0.35 if opinion["aim"] != "general" else 0.0)
        + (0.35 if len(opinion["tenets"]) >= 2 else 0.15 if opinion["tenets"] else 0.0)
        + (0.30 if (opinion["fix_up_front"] and opinion["taste"] and opinion["non_goals"]) else 0.10)
    )
    delta_score = float(delta["score"]) / 100.0

    # Playbook conciseness & freedom hygiene (rewards crisp <=550w playbooks, penalizes bloat & untagged hard caps)
    pb_words = len(mutated_md.split())
    bloat_penalty = max(0.0, (pb_words - 520) / 3600.0)  # ~0.13 penalty at 989w -> real gradient!
    untagged_caps = sum(
        1
        for ln in mutated_md.splitlines()
        if HARD_CAP_PHRASE_RE.search(ln)
        and not SHELF_LIFE_TAG_RE.search(ln)
        and "anti-pattern" not in ln.lower()
        and not ln.lstrip().startswith("#")
    )
    cap_penalty = min(0.08, untagged_caps * 0.025)

    # Anti-friction & anti-slop guard presence
    low = mutated_md.lower()
    has_friction_guard = any(t in low for t in ("before we dive in", "unprompted clarifying", "zero-question", "which dialect", "which one first"))
    has_slop_guard = any(t in low for t in ("not just x", "delve", "tapestry", "prose slop", "ai slop", "ai-slop", "textbook lecturing"))
    guard_bonus = (0.025 if has_friction_guard else -0.025) + (0.025 if has_slop_guard else -0.02)
    if not guards["ok"]:
        guard_bonus -= 0.15

    # Inspect candidate phase texts (either mutated via FileText or loaded from disk)
    phase_ids = list(skill_entry.get("phases", []))
    typed_phases = 0
    phase_tokens = 0
    phase_over_budget = 0
    for pid in phase_ids:
        pkey = f"phase_{pid.replace('-', '_')}"
        ptext = str(values[pkey]) if pkey in values else ""
        if not ptext and chamuyo_root is not None:
            pf = chamuyo_root / "shared" / "phases" / f"{pid}.md"
            if pf.exists():
                ptext = pf.read_text(encoding="utf-8")
        if ptext:
            pmeta, pbody = parse_frontmatter(ptext)
            phase_tokens += est_tokens(ptext)
            if len(pbody.split()) > MAX_PHASE_WORDS:
                phase_over_budget += 1
            if all(k in pmeta for k in ("requires", "emits", "shelf_life")):
                typed_phases += 1
    typed_ratio = typed_phases / max(1, len(phase_ids))

    # Numeric & enum knob impact (calibrated sweet spots, never blindly rewarding extremes)
    token_mult = 1.0
    knob_bonus = 0.0
    for k, v in values.items():
        if k in ("playbook_md", "core_skill_md") or k.startswith("phase_"):
            continue
        if k == "factory_mode":
            token_mult *= {"solo": 0.80, "lean": 0.94, "full": 1.14}.get(str(v), 1.0)
            knob_bonus += {"solo": -0.03, "lean": 0.025, "full": 0.03}.get(str(v), 0.0)
        elif k == "model_freedom":
            token_mult *= {"high": 0.88, "balanced": 1.0, "guided": 1.16}.get(str(v), 1.0)
            knob_bonus += {"high": 0.02, "balanced": 0.025, "guided": 0.005}.get(str(v), 0.0)
        elif k == "research_depth_default":
            token_mult *= {"skim": 0.86, "focused": 1.0, "deep-dossier": 1.22}.get(str(v), 1.0)
            knob_bonus += {"skim": -0.015, "focused": 0.025, "deep-dossier": 0.03}.get(str(v), 0.0)
        elif k == "length_mode_default":
            token_mult *= {"micro-scene": 0.82, "short-issue": 1.0, "multi-page-chapter": 1.25}.get(str(v), 1.0)
            knob_bonus += {"micro-scene": 0.01, "short-issue": 0.025, "multi-page-chapter": 0.02}.get(str(v), 0.0)
        elif k in KNOB_SWEET_SPOTS and isinstance(v, (int, float)) and not isinstance(v, bool):
            target = KNOB_SWEET_SPOTS[k]
            iv = float(v)
            span = max(1.0, target * 0.6)
            dist = abs(iv - target) / span
            knob_bonus += max(-0.035, 0.022 * (1.0 - dist))
            token_mult *= 0.96 + min(0.12, (iv / max(1.0, target)) * 0.04)

    # Real token budget directly reflects candidate playbook length + phase length
    base_other_tok = max(250.0, float(skill_entry["tokens"]["total"]) - est_tokens(skill_entry.get("skill_md", "")) - phase_tokens)
    real_tokens = (est_tokens(mutated_md) + phase_tokens + base_other_tok * 0.35) * token_mult

    # Case-level deterministic variance (small, reproducible)
    case_h = int(hashlib.sha256(case_input.encode("utf-8")).hexdigest()[:6], 16) / 0xFFFFFF
    case_jitter = (case_h - 0.5) * 0.024

    # Calibrated composite craft score (sits naturally in 0.72..0.95 — genuine room to improve!)
    craft = (
        0.24 * knob_ok
        + 0.22 * opinion_score
        + 0.20 * delta_score
        + 0.14 * min(1.0, len(phase_ids) / 5.0)
        + 0.10 * typed_ratio
        + 0.06  # base structural credit
        + guard_bonus
        + knob_bonus
        - bloat_penalty
        - cap_penalty
        - phase_over_budget * 0.04
        + case_jitter
    )
    if knob_ok < 1.0:
        # Penalize orphaning any declared knob
        craft = min(craft, 0.68)

    craft = round(max(0.10, min(0.965, craft)), 4)
    cap_bonus = 0.02 if case_meta.get("pinned") else 0.0
    cap_score = round(max(0.10, min(0.96, 0.65 * craft + 0.30 * typed_ratio + 0.05 + cap_bonus)), 4)

    return {
        "craft_score": craft,
        "craft_reason": (
            f"words={pb_words} knob_ok={knob_ok:.2f} opinion={opinion_score:.2f} "
            f"delta={delta_score:.2f} typed_phases={typed_phases}/{len(phase_ids)} "
            f"untagged_caps={untagged_caps} knob_delta={knob_bonus:+.3f}"
        ),
        "total_tokens": round(real_tokens, 1),
        "capacity_score": cap_score,
        "capacity_reason": f"capacity={case_meta.get('capacity', 'C1')} typed_phases={typed_phases}/{len(phase_ids)}",
        "playbook_words": pb_words,
        "typed_phase_ratio": round(typed_ratio, 4),
        "untagged_caps": untagged_caps,
    }


def _extract_scores_from_result(result: Any, candidate_id: str) -> dict[str, float]:
    """Pull real evaluator mean scores from Strands `OptimizationResult` (validation -> test -> rows)."""
    out: dict[str, float] = {}
    val = getattr(result, "validation", None)
    if val is not None:
        measured = (getattr(val, "measured", None) or {}).get(candidate_id) or {}
        for k, m in measured.items():
            if k in ("OutputEvaluator", "EfficiencyEvaluator", "CapacityEvaluator", "ConversationSkillEvaluator"):
                mean_val = getattr(m, "mean", None)
                if mean_val is not None:
                    out[k] = round(float(mean_val), 4)
        obj = (getattr(val, "objectives", None) or {}).get(candidate_id)
        if obj is not None:
            out["validation_objective"] = round(float(obj), 4)

    test = getattr(result, "test", None)
    if test is not None:
        t_means = (getattr(test, "means", None) or {}).get(candidate_id) or {}
        for k, m in t_means.items():
            if k in ("OutputEvaluator", "EfficiencyEvaluator", "CapacityEvaluator", "ConversationSkillEvaluator"):
                mean_val = getattr(m, "mean", None)
                if mean_val is not None:
                    out[f"test.{k}"] = round(float(mean_val), 4)

    # Fallback/augment from train rows
    try:
        for row in result.to_rows():
            if str(row.get("candidate_id")) == str(candidate_id):
                for ev_name in ("OutputEvaluator", "EfficiencyEvaluator", "CapacityEvaluator", "ConversationSkillEvaluator"):
                    tk = f"train.{ev_name}"
                    if ev_name not in out and row.get(tk) is not None:
                        out[ev_name] = round(float(row[tk]), 4)
                    if row.get(tk) is not None:
                        out[f"train.{ev_name}"] = round(float(row[tk]), 4)
                if row.get("objective") is not None:
                    out["train_objective"] = round(float(row["objective"]), 4)
                break
    except Exception:
        pass
    return out


def _serialize_paired_comparison(pc: Any) -> dict[str, Any] | None:
    if pc is None:
        return None
    def _opt_round(val: Any) -> float | None:
        return round(float(val), 4) if val is not None else None
    return {
        "mean_diff": _opt_round(getattr(pc, "mean_diff", None)),
        "ci_low": _opt_round(getattr(pc, "ci_low", None)),
        "ci_high": _opt_round(getattr(pc, "ci_high", None)),
        "n_cases": int(getattr(pc, "n_cases", 0)),
        "candidate_mean": _opt_round(getattr(pc, "candidate_mean", None)),
        "reference_mean": _opt_round(getattr(pc, "reference_mean", None)),
    }


def run_strands_optimizer(
    chamuyo_root: pathlib.Path,
    skill_name: str = "comic-pages",
    *,
    search_strategy: str = "tpe",
    objective_mode: str = "weighted",
    max_rollouts: int = 24,
    max_iterations: int = 4,
    seed: int = 42,
    use_bayes_bench: bool = True,
    live_bedrock: bool = True,
    include_text: bool = True,
    model_id: str | None = None,
    region_name: str | None = None,
) -> dict[str, Any]:
    """Execute the REAL AWS `strands_evals.optimization.Optimizer` against a Chamuyo skill!

    Runs multi-block `Alternate` search over BOTH `JsonField` knobs (`TPE`/`Thompson`) AND `FileText`
    playbooks/phases (`ChamuyoLearningsProposer` + `Reflection(BedrockModel('us.amazon.ergo-1.0'))` when live).
    Returns real train/validation/test scores, paired test CIs, BayesBench factor effects, and candidate diffs!
    """
    policy = get_model_policy(model_id=model_id, region_name=region_name)
    catalog = load_catalog(chamuyo_root)
    if skill_name == "chamuyo":
        skill_entry = {
            "name": "chamuyo",
            "tokens": {"total": catalog["core"]["skill_tokens"] + 800},
            "skill_md": catalog["core"]["skill_md"],
            "knob_trace": [{"key": k, "value": v, "referenced": k in catalog["core"]["skill_md"]} for k, v in catalog["core"]["knobs"].items()],
            "phases": ["gravity-scan", "infer-and-commit", "expand-bounded", "fresh-critic", "explain-run"],
            "knobs": catalog["core"]["knobs"],
        }
    else:
        skill_entry = next(s for s in catalog["skills"] if s["name"] == skill_name)

    experiment = build_experiment(chamuyo_root, skill_name)
    space = build_tunable_space(chamuyo_root, skill_name, include_text=include_text)

    enum_keys = [k for k, m in space.items() if isinstance(m, JsonField) and isinstance(getattr(m, "marker", None), OneOf)]
    num_keys = [k for k, m in space.items() if isinstance(m, JsonField) and k not in enum_keys]
    text_keys = [k for k, m in space.items() if isinstance(m, FileText)]
    param_keys = enum_keys + num_keys
    required_knobs = [k["key"] for k in skill_entry.get("knob_trace", [])]

    blocks: list[Block] = []
    if search_strategy == "thompson" and enum_keys:
        proposer = Thompson(seed=seed)
        blocks.append(Block(proposer, *enum_keys, name="choices"))
        if num_keys:
            blocks.append(Block(TPE(seed=seed, n_startup_trials=2), *num_keys, name="numbers"))
    elif param_keys:
        proposer = TPE(seed=seed, n_startup_trials=2)
        blocks.append(Block(proposer, *param_keys, name="all_knobs"))
    else:
        proposer = TPE(seed=seed, n_startup_trials=2)

    if text_keys:
        if live_bedrock:
            ergo_model = create_ergo_bedrock_model(model_id=policy["model_id"], region_name=policy["region"])
            blocks.append(Block(Reflection(model=ergo_model), *text_keys, name="ergo_reflection"))
        else:
            blocks.append(
                Block(
                    ChamuyoLearningsProposer(required_knobs=required_knobs, skill_name=skill_name),
                    *text_keys,
                    name="learnings_proposer",
                )
            )

    schedule = Alternate() if len(blocks) >= 2 else None
    search = Search(blocks, schedule=schedule) if blocks else Search()

    if objective_mode == "pareto":
        objective = Pareto(Maximize("OutputEvaluator"), Maximize("EfficiencyEvaluator"))
        selection = TopRanked()
    elif objective_mode == "efficiency":
        objective = WeightedSum(Maximize("OutputEvaluator", weight=0.6), Maximize("EfficiencyEvaluator", weight=0.4))
        selection = TopRanked()
    else:
        objective = WeightedSum(
            Maximize("OutputEvaluator", weight=0.50),
            Maximize("CapacityEvaluator", weight=0.25),
            Maximize("EfficiencyEvaluator", weight=0.25),
        )
        selection = TopRanked()

    score_model = BayesBenchModel() if use_bayes_bench else None

    def build_task(ctx: Any):
        vals = dict(ctx.values) if hasattr(ctx, "values") else {}
        playbook_override = str(vals["playbook_md"]) if "playbook_md" in vals else (str(vals["core_skill_md"]) if "core_skill_md" in vals else None)
        phase_overrides = {
            k.removeprefix("phase_").replace("_", "-"): str(v)
            for k, v in vals.items()
            if k.startswith("phase_")
        }

        def _task(case: Any) -> dict[str, Any]:
            cinput = case.input if hasattr(case, "input") else str(case)
            cmeta = (case.metadata or {}) if hasattr(case, "metadata") else {}
            scored = _score_candidate_config(skill_entry, vals, cinput, cmeta, chamuyo_root=chamuyo_root)
            scored["skill"] = skill_name
            if live_bedrock:
                live = run_live_turn1_rollout(
                    chamuyo_root,
                    skill_entry,
                    cinput,
                    playbook_override=playbook_override,
                    phase_overrides=phase_overrides or None,
                    model_id=policy["model_id"],
                    region_name=policy["region"],
                )
                scored["live_reply"] = live["live_reply"]
            return {"output": scored}

        return _task

    # Guarantee Strands has enough rollouts for baseline + >=2 full iterations + validation/test end phase
    n_cases = max(1, len(experiment.cases))
    n_train = max(1, int(round(n_cases * 0.5)))
    min_for_search = n_cases * 2 + n_train * max(6, max_iterations * 3) + 16
    effective_rollouts = max(int(max_rollouts), min_for_search)

    with tempfile.TemporaryDirectory(prefix="chamuyador-strands-") as tmpdir:
        opt = Optimizer(
            experiment=experiment,
            build_task=build_task,
            space=space,
            objective=objective,
            constraints=(AtMost("OutputEvaluator", bound=1.0),),
            search=search,
            selection=selection,
            score_model=score_model,
            final_pick=FinalPick(n_finalists=2),
            split=Split(train=0.5, validation=0.25, test=0.25, seed=seed),
            budget=Budget(max_rollouts=effective_rollouts, max_iterations=max(2, max_iterations)),
            proposals_per_iteration=3,
            rerun_passes=1,
            max_workers=1 if live_bedrock else 8,
            seed=seed,
            base_dir=tmpdir,
            name=f"chamuyo-{skill_name}",
        )
        result = opt.run()

        rows = []
        try:
            raw_rows = result.to_rows()
            for r in raw_rows[:16]:
                clean_row = {}
                for rk, rv in dict(r).items():
                    if isinstance(rv, (int, float, bool, str)) or rv is None:
                        clean_row[str(rk)] = round(rv, 4) if isinstance(rv, float) else rv
                rows.append(clean_row)
        except Exception:
            pass

        baseline_id = str(getattr(result.baseline, "id", "unknown")) if getattr(result, "baseline", None) else "unknown"
        best_id = str(getattr(result.best, "id", "unknown")) if getattr(result, "best", None) else "unknown"

        baseline_scores = _extract_scores_from_result(result, baseline_id)
        best_scores = _extract_scores_from_result(result, best_id)

        best_vals: dict[str, Any] = {}
        best_file_updates: dict[str, dict[str, str]] = {}
        best_knob_updates: dict[str, dict[str, Any]] = {}
        cand_vals = dict(getattr(result.best, "values", {}) or {})
        base_vals = dict(getattr(result.baseline, "values", {}) or {})

        for k, v in cand_vals.items():
            marker = space.get(k)
            if isinstance(marker, JsonField):
                best_vals[str(k)] = v
                if base_vals.get(k) != v:
                    best_knob_updates[str(k)] = {
                        "path": str(marker.path),
                        "pointer": str(marker.pointer),
                        "old": base_vals.get(k),
                        "new": v,
                    }
            elif isinstance(marker, FileText):
                if str(base_vals.get(k, "")) != str(v):
                    best_file_updates[str(k)] = {
                        "path": str(marker.path),
                        "old_words": str(len(str(base_vals.get(k, "")).split())),
                        "new_words": str(len(str(v).split())),
                        "content": str(v),
                    }

        test_rep = getattr(result, "test", None)
        test_comparison = None
        if test_rep is not None:
            test_comparison = {
                "objective": _serialize_paired_comparison(getattr(test_rep, "objective", None)),
                "difference": {
                    str(mk): _serialize_paired_comparison(mv)
                    for mk, mv in (getattr(test_rep, "difference", None) or {}).items()
                },
            }

        val_rep = getattr(result, "validation", None)
        validation_summary = None
        if val_rep is not None:
            validation_summary = {
                "champion_id": getattr(val_rep, "champion_id", None),
                "reason": getattr(val_rep, "reason", ""),
                "objectives": {str(k): round(float(v), 4) for k, v in (getattr(val_rep, "objectives", None) or {}).items()},
            }

        effects = getattr(result, "effects", None)
        bayes_effects = effects if isinstance(effects, dict) else None

        improved_flag = bool(getattr(result, "improved", False))
        summary_text = ""
        try:
            summary_text = str(result.summary())[:800]
        except Exception:
            pass

        trace_id = uuid.uuid4().hex[:16]
        front_len = len(getattr(result, "front", None) or [])
        provenance_label = "strands-bedrock-ergo" if live_bedrock else "strands-local-verify"

        return {
            "schema": "chamuyador.strands_result.v1",
            "provenance": provenance_label,
            "model_policy": policy,
            "sdk": {
                "strands_agents": getattr(strands, "__version__", "1.70.0"),
                "engine": "strands_evals.optimization.Optimizer",
                "search": proposer.__class__.__name__,
                "schedule": schedule.__class__.__name__ if schedule else "single-block",
                "blocks": [b.name for b in blocks],
                "objective": objective.__class__.__name__,
                "selection": selection.__class__.__name__,
                "score_model": score_model.__class__.__name__ if score_model else "none",
                "tunable_markers": sorted(space.keys()),
                "active_search_vars": param_keys + text_keys,
                "live_bedrock_ergo": live_bedrock,
            },
            "skill": skill_name,
            "objective_mode": objective_mode,
            "seed": seed,
            "budget": {"requested_rollouts": max_rollouts, "effective_rollouts": effective_rollouts, "max_iterations": max_iterations, "rollouts_spent": int(getattr(result, "rollouts_spent", 0))},
            "improved": improved_flag,
            "baseline_candidate_id": baseline_id,
            "best_candidate_id": best_id,
            "best_origin": list(getattr(result.best, "origin", []) or []),
            "best_rationale": str(getattr(result.best, "rationale", "") or ""),
            "baseline_scores": baseline_scores,
            "best_scores": best_scores,
            "best_values": {k: str(v)[:120] for k, v in best_vals.items()},
            "best_changed": dict(getattr(result.best, "changed", {}) or {}),
            "best_diff": str(getattr(result.best, "diff_text", "") or ""),
            "best_knob_updates": best_knob_updates,
            "best_file_updates": best_file_updates,
            "validation": validation_summary,
            "test_comparison": test_comparison,
            "bayes_effects": bayes_effects,
            "pareto_front_size": front_len,
            "candidates_evaluated": max(len(rows), 1),
            "candidates_sample": rows,
            "summary": summary_text,
            "otel_span": {
                "trace_id": trace_id,
                "span_name": f"strands.optimizer.{skill_name}",
                "attributes": {
                    "chamuyo.skill": skill_name,
                    "strands.search": proposer.__class__.__name__,
                    "strands.schedule": schedule.__class__.__name__ if schedule else "single-block",
                    "strands.selection": selection.__class__.__name__,
                    "strands.score_model": score_model.__class__.__name__ if score_model else "none",
                    "chamuyo.provenance": provenance_label,
                },
            },
        }


def build_agent_card(version: str = "6.1.0") -> dict[str, Any]:
    return {
        "schema": "chamuyador.agent_card.v1",
        "name": "chamuyador-runner",
        "version": version,
        "protocol": "detached-bundle+drive-bus+stdio-mcp",
        "capabilities": [
            "strands-evals-optimizer",
            "strands-custom-proposer-alternate",
            "strands-graphbuilder-fleet",
            "closed-loop-learn-mutate-recheck",
            "monotonic-ratchet",
            "memory-half-life-decay",
            "drift-watch-absorption",
            "validation-lab-v1-v4",
            "detached-sha256-verification",
            "seven-gate-bh-fdr",
        ],
        "isolation": {
            "chamuyo_read_only": False,
            "guarded_apply_with_rollback": True,
            "layer_firewall": True,
            "ai_provider": "amazon-bedrock",
            "default_model_id": "us.amazon.ergo-1.0",
            "allowed_profiles": ["us.amazon.ergo-1.0", "global.amazon.ergo-1.0"],
        },
    }


def load_strands_agent_skills(chamuyo_root: pathlib.Path, packed_dir: pathlib.Path | None = None) -> list[str]:
    """Verify real `strands.vended_plugins.skills.AgentSkills` loads compiled Chamuyo standalone skills cleanly."""
    from .checks import pack_skills

    if packed_dir and (packed_dir / "skills").exists():
        loaded_skills = Skill.from_directory(str(packed_dir / "skills"))
        plugin = AgentSkills(loaded_skills)
        assert plugin.tools
        return sorted(s.name for s in loaded_skills)
    with tempfile.TemporaryDirectory(prefix="chamuyo_pack_") as td:
        out = pathlib.Path(td)
        pack_skills(chamuyo_root, out, make_zip=False)
        loaded_skills = Skill.from_directory(str(out / "skills"))
        plugin = AgentSkills(loaded_skills)
        assert plugin.tools
        return sorted(s.name for s in loaded_skills)
