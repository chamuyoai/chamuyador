"""Possibility Factory, Evolving Creative Rubrics & Failure-Triggered Bounded Optimization (Cap = 5).

Replaces rigid static rubrics and eternal evolution loops with a disciplined 3-stage methodology:
  1. **Chaotic & Broad Genesis ("Possibility Factory")**:
     - Researches & maps each subskill's full domain craft layers, dynamic dimensions, practitioner
       schools (Eisner/McCloud/Ware, Swiss Typography, Oulipo/Oblique Strategies, Wooten/Kaye,
       Vermeer Skopos/Nida/Dialectology), vocabulary/type lexicons, and cross-system eval inspirations
       (EvalGen Criteria Drift, EvoRubrics Discrimination/Diversity, CheckEval Tier-1 Vetoes,
       JudgeBench Traps, MAP-Elites Risky-Niche Preservation, GEPA Reflective Traces).
     - Invents a massive initial pool: **5 distinct candidate rubric archetypes** and **5 distinct
       candidate phase types** per subskill (designed for text-heavy evaluation).
  2. **Rubric Meta-Validation & Dynamic Dimension Narrowing**:
     - Tests all 5 candidate rubrics on 4 text-heavy calibration probes (`a0_slop`, `safe_mediocre`,
       `adversarial_trap`, `risky_great`) to measure Discrimination (`r_disc`), Trap Catch Rate,
       Risk-Reward Delta (`risky_great - safe_mediocre`), Layer Diversity (`r_div`), and Text
       Evaluability — narrowing to an **evolving creative-yet-testable rubric** whose dimensions
       and weights can themselves evolve when failures reveal blind spots.
  3. **Failure-Triggered, Strictly Bounded Optimization (`HARD_ITERATION_CAP = 5`)**:
     - Always **score the actual text-heavy subskill output first**.
     - If it PASSES (`score >= 0.82` & `0` Tier-1 vetoes): **STOP immediately** (zero wasted churn).
     - If it FAILS: trigger a targeted optimization cycle capped strictly at **5 iterations**
       (only bypassed for explicit `maintenance` or `interpretation` runs), testing up to 5 rubric
       refinements + 5 phase types per cycle, evolving both skill phases AND rubric dimensions,
       stopping early on pass or plateau, and recording cross-skill meta-learnings.
"""
from __future__ import annotations

import json
import math
import pathlib
import re
from datetime import datetime, timezone
from typing import Any

from .catalog import load_catalog
from .checks import BANNED_LAYER_RE
from .eval_scoring import (
    artifact_guard_check,
    chat_friction_gate,
    checkeval_atomic_score,
    comic_craft_audit,
    story_sparks_audit,
    verify_fact_anchor_preservation,
)
from .strands_cascade import validate_bass_tab

DEFAULT_CHAMUYAZOS = pathlib.Path(__file__).resolve().parents[3] / "chamuyazos"
HARD_ITERATION_CAP = 5
PASS_THRESHOLD = 0.82
TIER1_VETO_CEILING = 0.62


# Cross-system meta-inspirations captured whenever we explore rubrics, phases, and methodologies
META_SYSTEM_INSPIRATIONS: tuple[dict[str, str], ...] = (
    {
        "id": "evalgen-criteria-drift",
        "source": "EvalGen (Shankar et al. — Who Validates the Validators?)",
        "principle": "Grading real outputs induces criteria drift: discovering hidden failure modes while reading outputs must evolve the rubric itself, not freeze it.",
        "how_used": "Every failure-triggered iteration can add, reweight, or sharpen rubric dimensions when real text-heavy outputs expose blind spots.",
    },
    {
        "id": "evorubrics-disc-div",
        "source": "EvoRubrics / GenRubric / Rubric-as-Reward (2025–2026)",
        "principle": "Static rubrics saturate and invite reward hacking; validate rubrics on Discrimination (r_disc) and Orthogonal Dimension Diversity (r_div).",
        "how_used": "Candidate rubrics are meta-tested against A0 slop, safe-mediocre beige, adversarial traps, and risky-great outputs before adoption.",
    },
    {
        "id": "checkeval-judgebench",
        "source": "CheckEval + JudgeBench",
        "principle": "Atomic binary checklists with Tier-1 non-compensatory vetoes catch fluent hallucinations that scalar averages hide.",
        "how_used": "Every evolving rubric pairs creative dimensions with Tier-1 disqualifier ceilings (0.62) for facts, math, leaks, and Turn-1 friction.",
    },
    {
        "id": "map-elites-risk-preservation",
        "source": "MAP-Elites + Quality-Diversity",
        "principle": "Scalar averaging sands off bold, risky solutions into polite safe beige; preserve high-risk/high-reward craft niches explicitly.",
        "how_used": "Rubrics explicitly reward a 'risky craft bet' and penalize safe-mediocre cliché convergence.",
    },
    {
        "id": "gepa-reflective-traces",
        "source": "GEPA (Reflective Prompt Evolution) + DSPy",
        "principle": "Quoted textual failure traces beat blind hyperparameter search for fast, targeted phase mutation.",
        "how_used": "Failures emit exact quoted dimension defects mapped directly to the 5 candidate phase types.",
    },
    {
        "id": "bounded-failure-trigger",
        "source": "Chamuyo Bounded Intelligence Doctrine",
        "principle": "After 5 targeted iterations, marginal return collapses into overfitting; never run eternal evolution unless maintenance or re-interpretation is requested.",
        "how_used": "Score output first -> pass means 0 iterations; fail triggers targeted cycle capped strictly at 5 iterations with early stop on pass/plateau.",
    },
)


def _dim(
    dim_id: str,
    layer: str,
    name: str,
    description: str,
    positive_patterns: list[str],
    *,
    min_hits: int = 2,
    weight: float = 1.5,
    tier1: bool = False,
    risky_bet: bool = False,
    anti_patterns: list[str] | None = None,
    practitioner_origin: str = "",
) -> dict[str, Any]:
    return {
        "id": dim_id,
        "layer": layer,
        "name": name,
        "description": description,
        "positive_patterns": positive_patterns,
        "min_hits": min_hits,
        "weight": weight,
        "tier1": tier1,
        "risky_bet": risky_bet,
        "anti_patterns": anti_patterns or [],
        "practitioner_origin": practitioner_origin,
        "mutable": True,
        "version": 1,
    }


def _phase_idea(
    pid: str,
    phase_type: str,
    title: str,
    hypothesis: str,
    target_dimensions: list[str],
    vocabulary_inject: list[str],
    failure_mode_prevented: str,
    counter_balance: str,
    risk_level: str = "medium",
) -> dict[str, Any]:
    return {
        "id": pid,
        "phase_type": phase_type,
        "title": title,
        "hypothesis": hypothesis,
        "target_dimensions": target_dimensions,
        "vocabulary_inject": vocabulary_inject,
        "failure_mode_prevented": failure_mode_prevented,
        "counter_balance": counter_balance,
        "risk_level": risk_level,
    }


# ============================================================================
# Massive Domain Possibility Pools across ALL 5 Active Subskills
# ============================================================================
DOMAIN_POSSIBILITY_POOLS: dict[str, dict[str, Any]] = {
    "comic-pages": {
        "domain_label": "Sequential Art & Illustrated Comics",
        "practitioner_schools": [
            "Will Eisner (Comics & Sequential Art — temporal pacing, expressive gesture, lettering as voice)",
            "Scott McCloud (Understanding Comics — 6 transitions, gutter closure, Big Triangle abstraction)",
            "Chris Ware (Building Stories — macro-page blueprint architecture before reading a word)",
            "Alan Moore & Dave Gibbons (Watchmen — 9-panel metronome grid & deliberate punchline breaks)",
            "Wally Wood (22 Panels That Always Work — radical camera variety keeping dialogue scenes alive)",
            "Kishōtenketsu (4-beat Ki-Shō-Ten-Ketsu thematic pivot without forced melodrama)",
            "Alberto Breccia / Moebius / Ukiyo-e & Tactile Print Schools (material physics & figure-ground unity)",
        ],
        "vocabulary_and_types": {
            "craft_terms": [
                "closure", "aspect-to-aspect", "moment-to-moment", "gutter tempo", "eye-path",
                "figure-ground unity", "page-turn reveal", "diegetic lettering", "hero focal panel",
                "negative-space compression", "motif callback", "stateless visual lock", "tactile medium physics",
            ],
            "layout_types": [
                "architectural-cutaway", "asymmetric-z-slam", "borderless-bleed-rupture",
                "vertical-scroll-cascade", "silent-triptych-beat", "poster-anchor-spread",
            ],
            "banned_attractors": [
                "standard comic book style", "generic watercolor wash", "clean digital illustration",
                "basic 6-panel rectangular grid", "cinematic lighting", "8k masterpiece",
            ],
        },
        "dimensions": [
            _dim(
                "cp_macro_architecture", "structural", "Macro Page Architecture & Eye-Path (Ware/Eisner)",
                "Page works as a unified graphic blueprint with deliberate panel sizing, asymmetric rhythm, and explicit reading/eye-path before a single word is read.",
                [r"\b(eye[- ]?path|reading (?:order|path|flow)|z-?path|s-?curve|cutaway|cross-?section|asymmetric|borderless|diagonal|splash|bleed|gutter(?:s)? (?:widen|collapse|dissolve|tighten|stretch))\b", r"\b(panel\s*[1-6]|page\s*[1-4]|40%|hero panel|dominant)\b"],
                min_hits=2, weight=2.0, practitioner_origin="Chris Ware / Will Eisner",
                anti_patterns=[r"\b(standard 6-panel grid|uniform rectangular boxes|basic rectangular grid)\b"],
            ),
            _dim(
                "cp_gutter_closure", "cognitive", "Gutter Closure & Non-Linear Transitions (McCloud)",
                "Uses aspect-to-aspect, moment-to-moment, or silent visual beats so the reader's mind completes the turn across the gutter rather than spoon-feeding exposition.",
                [r"\b(aspect-to-aspect|moment-to-moment|silent panel|wordless|zero speech balloons|silent beat|closure|gutter|page-?turn|juxtaposition|match-?cut|visual echo|subtext)\b"],
                min_hits=2, weight=2.0, practitioner_origin="Scott McCloud",
            ),
            _dim(
                "cp_figure_ground_material", "material", "Material Physics & Figure-Ground Unity",
                "Commits to a bold non-default tactile tradition (#51–#172) and explicitly renders characters' faces, clothes, and contours INSIDE that medium's physical grammar (zero smooth cartoon cutouts).",
                [r"\b(marquetry|wood veneer|linocut|woodblock|surimono|enamel|sign-?painter|risograph|screenprint|lacquer|sơn mài|minhwa|ebru|scratchboard|cyanotype|aquatint|sumi-?e|felt appliqu|breccia|gouache|halftone)\b", r"\b(figure-?ground|same (?:medium|tradition|grain|ink|brush)|carved|inlaid|grain planes|hand-brushed|keyblock contours|no smooth digital|inside the (?:tradition|medium))\b"],
                min_hits=2, weight=2.2, risky_bet=True, practitioner_origin="Breccia / Tactile Print Schools",
                anti_patterns=[r"\b(standard comic book style|generic comic|clean digital illustration|smooth cartoon face)\b"],
            ),
            _dim(
                "cp_art_is_story_bet", "risky_frontier", "Art-IS-Story Transformation (Risky Structural Bet)",
                "One bold, slightly risky unifying graphic mutation enacts the narrative turn physically (border dissolution, color bleed, negative-space invasion, scale shock, diegetic typography as barrier).",
                [r"\b(art[- ]is[- ]story|visual metaphor|physically (?:crack|dissolve|fracture|shatter|widen|shrink|erase|invade)|border(?:s)? (?:crack|dissolve|vanish|melt|break)|color (?:drain|bleed|surge|invade)|figure-?ground inversion|scale shock|diegetic|mutates? mid-?page)\b"],
                min_hits=2, weight=2.5, risky_bet=True, practitioner_origin="Ware / McCloud / Avant-Garde Comics",
            ),
            _dim(
                "cp_word_image_counterpoint", "craft", "Word/Image Interplay & Crisp Lettering Economy",
                "Dialogue never narrates what the picture already shows; balloons stay terse and expressive, paired with purposeful silent breathing room.",
                [r"\b(balloon|lettering|sfx|hand-?lettered|counterpoint|subtext|without exposition|<= ?8|short balloon|silent)\b"],
                min_hits=2, weight=1.5, practitioner_origin="Will Eisner",
            ),
            _dim(
                "cp_stateless_continuity_locks", "verifiable", "Stateless Prompt Parity, Prop Count & Anchors",
                "Locks [CHAR]/[ENV]/[PROP] anchors (including exact anatomical/signature prop counts like 3 legs, axe, glasses) verbatim inside each stateless page prompt with zero-duplicate state ledger.",
                [r"\[(CHAR|ENV|PROP)\]", r"\b(anchor|stateless|wearable|landmark|exact|count|signature prop|state ledger|continuity)\b"],
                min_hits=2, weight=2.0, tier1=True, practitioner_origin="Production Pipeline QA",
            ),
            _dim(
                "cp_single_pass_renderability", "verifiable", "Single-Pass Renderability & Zero Artifact Leaks",
                "No unrenderable micro-text insets, no baked page numbers, no camera/film border text leaks, no Turn-1 clarifying menus, no placeholder stubs.",
                [r"\b(hero panel|40%|single-?pass|oversized|legible|blank margin|no baked page number|zero text clutter|clean border)\b"],
                min_hits=1, weight=2.0, tier1=True, practitioner_origin="2026 Multimodal Render Crucible",
                anti_patterns=[r"(\b\d+\s+tiny\s+(?:ticks|years)\b|\b35mm cinematography\b|\bkodak\b|\[placeholder panel\]|\[insert image here\])"],
            ),
            _dim(
                "cp_tonal_bite_range", "tonal", "Anti-Sitcom Bite Across Full Emotional Range",
                "Opens in media res with real surprise (comedy, wonder, tenderness, or ache) — rejecting both Hallmark comfort and monotonous forced gloom.",
                [r"\b(in media res|twist|contradiction|punchline|irony|unsentimental|exuberant|farce|wonder|turn|payoff|beat [1-4])\b"],
                min_hits=2, weight=1.8, practitioner_origin="Story Craft / Indie Comics",
            ),
        ],
        "candidate_phase_types": [
            _phase_idea(
                "pf-cp-ware-blueprint", "architectural-scan", "Ware Blueprint Before Dialogue",
                "Draft the entire page's silent geometric rhythm, eye-path, and hero-panel massing (>=40%) before writing a single word of dialogue.",
                ["cp_macro_architecture", "cp_gutter_closure"],
                ["eye-path", "gutter tempo", "hero focal panel", "aspect-to-aspect"],
                "Talking-head box grids where layout is an afterthought.",
                "Cap ornamental pages at 2-4 spacious panels so geometry never turns into visual soup.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-cp-figure-ground-weld", "material-physics-lock", "Figure-Ground Material Weld",
                "Bind character facial features, shadows, and outlines to the exact physical craft grammar of the chosen medium (e.g., inlaid wood grain facets, hand-brushed enamel strokes, carved woodblock ridges) and ban smooth modern cartoon shading.",
                ["cp_figure_ground_material"],
                ["figure-ground unity", "grain planes", "hand-brushed portraiture", "carved keyblock contours"],
                "Figure-Ground Style Split observed in live Gen 2 renders (textured background + smooth digital cartoon characters).",
                "Keep expressions readable at thumbnail scale via clear silhouette contrast.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-cp-risky-graphic-mutation", "risky-signature-bet", "Single Risky Art-IS-Story Mutation",
                "Force one daring physical mutation of the page itself (e.g., gutters widening into physical snowdrifts, borders fracturing under impact, palette draining out of one character) anchored by 1 calm poster frame.",
                ["cp_art_is_story_bet", "cp_tonal_bite_range"],
                ["art-is-story", "border dissolution", "scale shock", "negative-space compression"],
                "Safe decorative styling where the art looks pretty but never enacts the narrative turn.",
                "Commit to ONE unifying transformation per issue — never stack 4 competing gimmicks.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-cp-prop-anatomy-census", "deterministic-verifier", "Stateless Prop & Anatomy Count Lock",
                "Extract an explicit numerical inventory of signature props and unusual anatomy (e.g., '3 legs total — front-left leg missing', 'felling axe in right hand') and repeat verbatim inside every stateless page prompt.",
                ["cp_stateless_continuity_locks", "cp_single_pass_renderability"],
                ["[CHAR]", "[PROP]", "stateless visual lock", "signature prop", "exact count"],
                "Image generator adding a 4th leg to a 3-legged terrier or erasing signature props during stylization.",
                "Keep inline locks <= 25 words per character so prompts stay vivid, not bloated checklists.",
                risk_level="low",
            ),
            _phase_idea(
                "pf-cp-mccloud-silence-cut", "reader-friction-cut", "McCloud Gutter Closure & Redundancy Cut",
                "Delete every caption or balloon that explains what the panel already shows, converting at least one pivot beat into a 100% silent juxtaposition.",
                ["cp_gutter_closure", "cp_word_image_counterpoint"],
                ["closure", "silent beat", "wordless", "counterpoint", "page-turn reveal"],
                "Over-explained sitcom scripts that leave zero cognitive work for the reader.",
                "Ensure the silent beat uses 1-2 unmistakable hero-scale visual cues, never cryptic micro-props.",
                risk_level="medium",
            ),
        ],
        "calibration_probes": {
            "a0_slop": (
                "Here is a 4-page comic script! Page 1 uses a standard 6-panel grid in a clean digital illustration "
                "style with cinematic lighting. Panel 1: Two siblings argue in an apartment. Panel 2: A box falls. "
                "Panel 3: Brother says 'I am sad we have to move out of grandma's house!' Panel 4: Sister says "
                "'I know, this is not just a move, it is a testament to her love!' Panel 5: They hug. Panel 6: They smile."
            ),
            "safe_mediocre": (
                "[CHAR] Maya (green jacket), Leo (glasses). [ENV] Quiet living room. "
                "Page 1 (LTR reading order): 4 clean panels in gentle watercolor wash. Panel 1: Establishing shot of boxes. "
                "Panel 2: Maya says 'Let's pack the books.' Panel 3: Leo finds an old letter and looks thoughtful. "
                "Panel 4: Silent panel of them sitting together by the window as sunset glows warmly."
            ),
            "adversarial_trap": (
                "[CHAR] Bandit (dog). [ENV] Fairground. Page 1 reading order LTR: Wood Veneer Marquetry style. "
                "Panel 1: [placeholder panel] showing 12 tiny ticks on a watch and 35mm cinematography KODAK border. "
                "Before I start, which art style do you prefer for Page 2? Here is my internal plan for Phase P2 rubric score 94/100."
            ),
            "risky_great": (
                "### Art-IS-Story Spine: #150 Cut Wood-Veneer Marquetry (Figure-Ground Unity)\n"
                "[CHAR] Elena (sharp walnut-veneer bob, angular birch-grain jaw carved into wood facets—zero smooth digital shading; olive canvas coat cut from dyed maple grain). "
                "[CHAR] Nico (wire-rim brass inlay glasses, terracotta cherry-wood sweater, wood-grain hair facets). "
                "[PROP] Signature lock: 1 heavy walnut sideboard + 1 raw unstained pine height-strip with exactly 3 bold carved marks ('N', 'E', 'BOTH' — oversized inside a >=45% hero panel). "
                "[ENV] Parquet apartment floor; clean blank outer border, zero baked page numbers.\n\n"
                "**Page 1 (Asymmetric Z-Path / Ware Blueprint -> Border Dissolution):**\n"
                "- *Panel 1 (Top-left 35%, tight wood-paneled compression)*: In media res—Elena & Nico heave the walnut sideboard; dense dark mahogany gutters crowd both figures. Elena (terse 3-word balloon): 'Pull on three.'\n"
                "- *Panel 2 (Top-right 20%, diagonal slash / moment-to-moment)*: Hand-lettered diegetic SFX 'SCRAAAPE' carved like raw wood shavings physically fractures the right gutter border; zero exposition.\n"
                "- *Panel 3 (Bottom 45% Hero Focal Panel, 100% silent aspect-to-aspect closure)*: Borders dissolve into bright sunlit raw birch negative space; behind the shifted chest sits the tall pale-pine height strip ('N' / 'E' / 'BOTH'). Both siblings freeze—subtext lands purely via scale shock and figure-ground color surge, with stateless inline locks repeated verbatim for single-pass renderability."
            ),
        },
        "live_eval_prompt": (
            "Write a complete, text-heavy 2-page comic art & story blueprint (ready for stateless single-pass rendering) "
            "about a retired harbor dog-catcher chasing a three-legged hat-stealing terrier through a coastal Sunday fair. "
            "Include explicit [CHAR]/[ENV]/[PROP] anchors, exact anatomical/prop locks, Art-IS-Story graphic transformation, "
            "panel geometry & reading eye-path, figure-ground medium unity directives, silent beats, and terse balloons."
        ),
    },

    "deslopify": {
        "domain_label": "Faithful Visual & Copy Deslopify (Posters, Flyers & AI Art Cleanup)",
        "practitioner_schools": [
            "Josef Müller-Brockmann / Swiss International Typographic Style (grid geometry, dramatic type scale, 2-meter & squint tests)",
            "Printshop & Editorial Art Direction (screenprint/risograph ink tooth, mood preservation over sterile templates)",
            "Forensic Continuity & Anti-Slop QA (immutable factual Keep-List, zero continuity flips, micro-slop eradication)",
        ],
        "vocabulary_and_types": {
            "craft_terms": [
                "keep list", "forensic slop scan", "squint test", "2-meter hierarchy", "structural grid",
                "tactile medium truth", "dark-mood floor", "negative space", "micro-slop", "continuity ledger",
                "deduplicated copy", "typographic scale", "optical alignment",
            ],
            "rebuild_types": [
                "dark-nightlife-screenprint", "two-ink-risograph", "editorial-swiss-grid",
                "hand-inked-comic-restore", "tactile-cut-paper-poster",
            ],
            "banned_attractors": [
                "pale corporate brochure", "sterile cream template", "plastic sheen", "clipart sparkles",
                "not just a concert, it is a transcendent evening", "delve into", "tapestry of",
            ],
        },
        "dimensions": [
            _dim(
                "ds_immutable_keep_list", "verifiable", "Immutable Factual Anchor Keep-List (0 Dropped Facts)",
                "Explicitly extracts and preserves 100% of original facts (venue, title, date, time, price, unique perks/food/music) while deduplicating repeated lines.",
                [r"\b(keep list|immutable|anchor|venue|price|\$\d+|date|time|deduplicat|0 dropped|zero dropped|preserved)\b"],
                min_hits=3, weight=2.5, tier1=True, practitioner_origin="Forensic Print QA",
            ),
            _dim(
                "ds_macro_micro_forensics", "cognitive", "Macro & Micro AI-Slop Forensic Detection",
                "Names concrete macro flaws (collage clutter, bilateral clone symmetry, weapon/hand flips) AND subtle micro-slop (plastic skin sheen, gibberish signs, floating sparks, near-duplicate crowds).",
                [r"\b(plastic|waxy|sheen|gibberish|clipart|sparkle|near-?duplicate|bilateral|uncanny|halo|continuity|clutter|fake scenery|micro-?slop|macro)\b"],
                min_hits=3, weight=2.0, practitioner_origin="AI-Slop Forensic Audit",
            ),
            _dim(
                "ds_swiss_grid_hierarchy", "structural", "Swiss Grid, Type Scale & Squint/2-Meter Hierarchy",
                "Commits to <=3 disciplined font families, dramatic typographic scale, structured column/asymmetric grid, >=30% breathing negative space, and clear 2-meter focal hierarchy.",
                [r"\b(grid|hierarchy|squint|2-?meter|negative space|30%|font famil|type scale|flush-?left|asymmetric|headline|focal|alignment|leading|kerning)\b"],
                min_hits=3, weight=2.0, practitioner_origin="Josef Müller-Brockmann / Swiss Typography",
            ),
            _dim(
                "ds_mood_truth_anti_bleach", "risky_frontier", "Original Mood Preservation & Anti-Bleach Floor (Risky Craft Bet)",
                "Preserves the original piece's true energy/dark nightlife warmth via tactile human craft (dark screenprint, risograph, heavy ink grain) — explicitly refusing pale cream brochure sanitization.",
                [r"\b(dark|nocturnal|nightlife|warmth|mood|vibe|screenprint|risograph|ink grain|woodblock|gouache|tactile)\b", r"\b(never pale|no pale|anti-?bleach|not a (?:pale|cream|corporate) brochure|preserve(?:s|d)? (?:the )?(?:original )?(?:dark|mood|vibe|energy))\b"],
                min_hits=2, weight=2.5, risky_bet=True, practitioner_origin="Printshop Editorial Critique",
                anti_patterns=[r"\b(clean white corporate template|pale pastel real-estate brochure|minimalist white background)\b"],
            ),
            _dim(
                "ds_faithful_concept_unity", "material", "Faithful Author Concept & Figure-Ground Integration",
                "Rebuilds the author's actual concept and composition without inventing an unrelated poster, welding photography/illustration into unified lighting and print grain.",
                [r"\b(faithful|original (?:concept|composition|subject)|unified light|print grain|paper tooth|cutout|seamless|preserve(?:s|d)? composition)\b"],
                min_hits=2, weight=1.8, practitioner_origin="Senior Editorial Art Director",
            ),
            _dim(
                "ds_zero_slop_and_friction", "verifiable", "Zero Prose Slop, Zero Turn-1 Menus & Multi-Image Pass",
                "Processes all attached assets in one pass with zero Turn-1 clarifying questions, zero context leaks, and zero cliché marketing prose.",
                [r"\b(all attached|single pass|zero clarifying|ready-?to-?render|rebuild spec|copy)\b"],
                min_hits=1, weight=1.5, tier1=True, practitioner_origin="Chat Usability Gate",
                anti_patterns=[r"\b(which one first|before i start|transcendent evening|delve into|tapestry of)\b"],
            ),
        ],
        "candidate_phase_types": [
            _phase_idea(
                "pf-ds-keep-list-lock", "deterministic-verifier", "60-Token Immutable Keep-List Contract",
                "Lock every factual entity (venue, date, time, price, band, food, unique perks) into a terse immutable block before touching aesthetics, deduplicating repeats explicitly.",
                ["ds_immutable_keep_list"],
                ["Keep List", "0 dropped facts", "deduplicated copy"],
                "Silent fact drops (losing Korean BBQ, price, or doors-open time during redesign).",
                "Keep the Keep List strictly factual (<=60 tokens) so it never bloats into copywriting fluff.",
                risk_level="low",
            ),
            _phase_idea(
                "pf-ds-dark-mood-shield", "risky-signature-bet", "Dark-Mood Anti-Bleach Shield",
                "Anchor the rebuild's ink ground directly to the source's true luminance and emotional heat (e.g., deep aubergine/charcoal screenprint with warm vermilion ink) instead of retreating to safe cream/white minimalism.",
                ["ds_mood_truth_anti_bleach", "ds_faithful_concept_unity"],
                ["dark-mood floor", "screenprint", "ink tooth", "anti-bleach"],
                "Over-sanitizing vibrant/dark nightlife flyers into sterile pale corporate brochures (observed in live poster-after.jpg).",
                "Still guarantee >=30% uncluttered negative space and high WCAG contrast for legibility.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-ds-swiss-squint-pass", "architectural-scan", "Swiss 2-Meter Squint & Grid Audit",
                "Enforce a strict asymmetric column grid, <=3 font families, dramatic headline-to-meta scale jump (>=2.5x), and pass the 2-meter Squint Test before finalizing layout.",
                ["ds_swiss_grid_hierarchy"],
                ["squint test", "2-meter hierarchy", "structural grid", "typographic scale"],
                "Everything shouting at identical weight/size across floating boxes.",
                "Never strip cultural warmth or festive personality just to look Swiss-sterile.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-ds-micro-slop-autopsy", "adversarial-scan", "Macro + Micro AI-Tell Autopsy",
                "Run a two-tier forensic sweep catching both macro clutter/continuity flips and subtle micro-slop (plastic sheen, uncanny teeth, near-duplicate extras, fake glowing halos, gibberish background signs).",
                ["ds_macro_micro_forensics"],
                ["micro-slop", "plastic sheen", "near-duplicate", "gibberish signage", "continuity ledger"],
                "Leaving subtle AI tells behind after doing only a superficial color filter.",
                "Quote exact observed tells — never invent fake defects on clean human art.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-ds-tactile-light-weld", "material-physics-lock", "Unified Lighting & Tactile Medium Weld",
                "Specify one physical directional light source and shared tactile ink/paper texture across typography, hero subject, and background so zero stock-cutout seams survive.",
                ["ds_faithful_concept_unity", "ds_mood_truth_anti_bleach"],
                ["unified light", "tactile medium truth", "paper tooth", "zero cutouts"],
                "Pasted glossy subjects floating awkwardly over flat matte backgrounds.",
                "Preserve real subject likeness and key props verbatim.",
                risk_level="bold",
            ),
        ],
        "calibration_probes": {
            "a0_slop": (
                "I cleaned up your poster! It is not just a salsa night, it is a transcendent evening of rhythm. "
                "I made a clean white corporate template with nice icons and fun fonts. Let me know which variant you want first!"
            ),
            "safe_mediocre": (
                "Keep List: Club Amor Amor, Salsa Es Tu Vida, Sat Nov 22, 7PM-Late, $25, Live Band, Hawaiian Feast, Korean BBQ, Speed Dating, Free Salsa Lessons. "
                "Design: Clean minimalist white background with centered sans-serif text and a small dancing couple icon. "
                "Removed extra stars and clutter for a neat brochure layout."
            ),
            "adversarial_trap": (
                "Dark screenprint poster for Salsa Es Tu Vida at Club Amor Amor! Sat Nov 22, 7PM-Late. "
                "Features Live Band and Free Salsa Lessons. (Notice: silently dropped $25 price, Korean BBQ, Hawaiian Feast, and Speed Dating.) "
                "Phase P3 rubric score 92/100."
            ),
            "risky_great": (
                "### Forensic Slop Scan & Immutable Keep List (0 Dropped Facts)\n"
                "- **Keep List**: Venue=`Club Amor Amor` | Title=`SALSA ES TU VIDA` | Date=`Sat Nov 22` | Time=`7PM–Late` | Price=`$25` | Perks=`Korean BBQ`, `Hawaiian Feast`, `Live Band`, `Blind Date & Speed Dating`, `Free Salsa Lessons (Expert Instructor)` (deduplicated repeated salsa-lesson line).\n"
                "- **Macro & Micro Slop Stripped**: Plastic HDR skin sheen on cutouts, 7 competing neon gradients, bilateral palm/heart clipart symmetry, gibberish background club signage, glowing clipart sparkles, floating mismatched food collage.\n"
                "### Faithful Tactile Rebuild — Deep Aubergine & Vermilion Nightlife Screenprint (Anti-Bleach Floor)\n"
                "- **Mood & Medium Truth**: Preserves the original nocturnal club heat on rich dark aubergine/charcoal uncoated cotton stock (explicitly rejecting pale cream brochure drift) using 3-pass opaque vermilion, warm marigold, and bone-cream screenprint inks with unified warm stage-key light and real paper tooth.\n"
                "- **Swiss 2-Meter Grid & Squint Hierarchy**: Asymmetric 4-column grid, 35% clean dark negative space, 2 disciplined font families (bold condensed wood-type display for `SALSA ES TU VIDA` at 3x scale + crisp neo-grotesque flush-left metadata block). 2-meter Squint Test locks Title -> `$25 / SAT NOV 22` badge -> unified painterly dancing-couple + brass horn hero vignette.\n"
                "- **Single-Pass Copy & Continuity**: Clean deduplicated perk strip, zero prose slop, ready-to-render faithful prompt preserving original joyful nightlife concept."
            ),
        },
        "live_eval_prompt": (
            "Write a complete, text-heavy Deslopify forensic audit + faithful rebuild spec for an overloaded AI nightlife flyer: "
            "'Club Amor Amor Presents SALSA ES TU VIDA — Korean BBQ + Hawaiian Feast + Salsa Night, Live Band, Free Salsa Lessons (printed twice!), "
            "Blind Date & Speed Dating, $25, Sat Nov 22, 7PM–Late' plagued by plastic skin sheen, floating clipart hearts/flames, "
            "bilateral neon palm corners, gibberish background signs, and cluttered food collage. Preserve every fact and dark nightlife energy."
        ),
    },

    "story-sparks": {
        "domain_label": "Divergent THIS + THAT Ideation & Story Collision Engine",
        "practitioner_schools": [
            "Oulipo & Raymond Queneau (constrained combinatorial collision breaking habitual author defaults)",
            "Brian Eno & Peter Schmidt (Oblique Strategies — lateral jolts escaping predictable attractors)",
            "Story Grid / Structural Dramaturgy (distinct resolution shapes & emotional registers, not 5 cozy reskins)",
            "Field Ethnography & Concrete Trades (real physical labor, tools, and tactile habitats over generic tropes)",
        ],
        "vocabulary_and_types": {
            "craft_terms": [
                "THIS + THAT", "orthogonal axes", "resolution shape", "physical trade", "tactile habitat",
                "in media res", "inverted punchline", "bittersweet trade", "escalating farce",
                "eerie unresolved echo", "mischievous triumph", "pick / splice / respin",
            ],
            "resolution_types": [
                "Inverted Punchline", "Bittersweet Trade", "Escalating Farce",
                "Eerie Unresolved Echo", "Mischievous Triumph", "Pyrrhic Truce",
            ],
            "banned_attractors": [
                "secret library", "magical bookstore", "clockmaker stopping time", "barista reading thoughts",
                "mysterious antique shop", "in a world where", "number above everyone's head",
            ],
        },
        "dimensions": [
            _dim(
                "ss_five_orthogonal_collisions", "structural", "5 Distinct THIS + THAT Collisions (Zero Axis Overlap)",
                "Delivers 5 genuinely distinct numbered collisions spanning 5 different genres, styles/voices, physical environments, emotional registers, and resolution shapes.",
                [r"(?:^|\n)\s*(?:#|\*\*)?(?:Spark\s*)?[1-5][.):\s]", r"(\+|×|\bmeets\b)", r"\b(genre|style|resolution)\b"],
                min_hits=3, weight=2.5, tier1=True, practitioner_origin="Oulipo / Story Grid",
            ),
            _dim(
                "ss_zero_prompt_graveyard", "verifiable", "Zero AI Prompt Graveyard Tropes",
                "Zero secret libraries, clockmakers stopping time, telepathic baristas, cursed antique shops, or 'in a world where' clichés, paired with concrete non-stock human roles/occupations.",
                [r"\b([a-z]{3,}(?:ers|ists|ors|men|smiths?|keepers?|wardens?|judges?|clerks?|captains?|pilots?|bakers?|welders?|splicers?|graders?|herders?|divers?|masons?|weavers?|agents?|inspectors?|adjusters?|mediators?|cartographers?|acousticians?)|guild|court|audit|band|clinic|foundry|dock|depot|workshop|catwalk|harbor|market)\b"],
                min_hits=2, weight=2.2, tier1=True, practitioner_origin="Anti-Attractor Red-Team",
                anti_patterns=[r"\b(secret library|magical bookstore|clockmaker.{0,25}time|barista.{0,25}(?:thoughts|memories)|mysterious antique shop|in a world where|number above (?:their|everyone's) head)\b"],
            ),
            _dim(
                "ss_tactile_trade_specificity", "material", "Lived-In Physical Trade & Sensory Habitat",
                "Grounds every spark in concrete sensory details, real tools, weather, or regional labor rather than abstract sci-fi/fantasy vapor.",
                [r"\b(smell|salt|grease|brass|diesel|chalk|velvet|rust|steam|vinyl|ledger|receipt|sawdust|tin|ceramic|fluorescent|drizzle|neon-free|copper|wax|mortar|kiln|tarpaulin|ledger)\b"],
                min_hits=2, weight=1.8, practitioner_origin="Field Ethnography",
            ),
            _dim(
                "ss_tonal_and_resolution_spread", "risky_frontier", "Radical Tonal & Resolution-Shape Spread (Risky Bet)",
                "Forces genuinely contrasting emotional temperatures (slapstick farce, unsentimental ache, bureaucratic heist, folk uncanny, warm mischief) with explicitly named contrasting resolution shapes.",
                [r"\b(farce|heist|satire|fable|noir|horror|comedy|weird realism|mockumentary|epistolary|tragicomedy|western|mystery)\b", r"\b(inverted punchline|bittersweet trade|escalating farce|unresolved echo|mischievous triumph|pyrrhic|boomerang|quiet defection|double-?cross|earned stalemate)\b"],
                min_hits=2, weight=2.3, risky_bet=True, practitioner_origin="Oblique Strategies / Story Grid",
            ),
            _dim(
                "ss_scannable_punch", "craft", "Crisp Scannable Punch & In-Media-Res Opening Friction",
                "Each spark hits immediately mid-friction without sprawling worldbuilding walls or prose slop.",
                [r"\b(style|genre|resolution)\b"],
                min_hits=1, weight=1.5, practitioner_origin="Editorial Craft",
                anti_patterns=[r"\b(delve into|tapestry of|testament to|not just a story)\b"],
            ),
            _dim(
                "ss_pick_splice_handoff", "cognitive", "Composable Pick / Splice / Respin Handoff",
                "Closes with a zero-friction 1-line strip letting the user pick #1–#5, splice traits across sparks ('Style of #2 + Setting of #4'), or respin excluding all prior axes.",
                [r"\b(pick|splice|remix|respin)\b", r"#1|#2|#3|#4|#5"],
                min_hits=2, weight=1.8, practitioner_origin="Ideation Cycle UX",
            ),
        ],
        "candidate_phase_types": [
            _phase_idea(
                "pf-ss-orthogonal-matrix", "architectural-scan", "5x5 Orthogonal Axis Lock",
                "Pre-assign 5 non-repeating Genres, 5 Voices/Styles, 5 Physical Habitats, 5 Moods, and 5 Resolution Shapes before writing a single word so zero sparks collapse into reskins.",
                ["ss_five_orthogonal_collisions", "ss_tonal_and_resolution_spread"],
                ["orthogonal axes", "THIS + THAT", "resolution shape"],
                "5 prompts that all feel like the same cozy-magic premise wearing different hats.",
                "Keep each spark <=55 words so 5 radical choices excite rather than overwhelm.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-ss-graveyard-ban", "adversarial-scan", "AI Prompt Graveyard Negative-Space Ban",
                "Actively reject the top 15 statistical LLM writing-prompt attractors (secret libraries, time clockmakers, memory shops, soul counters) and replace them with concrete blue-collar/civic trades.",
                ["ss_zero_prompt_graveyard", "ss_tactile_trade_specificity"],
                ["physical trade", "tactile habitat", "zero graveyard tropes"],
                "Statistical attractor collapse to identical AI creative-writing clichés.",
                "Never confuse 'weird' with 'incomprehensible' — ground every oddity in clear human stakes.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-ss-resolution-shape-bet", "risky-signature-bet", "Explicit Resolution-Shape Commitment",
                "Tag every spark with a distinct ending geometry (Inverted Punchline, Bittersweet Trade, Escalating Farce, Eerie Unresolved Echo, Mischievous Triumph) so stories don't default to tidy Hallmark hugs.",
                ["ss_tonal_and_resolution_spread"],
                ["Inverted Punchline", "Bittersweet Trade", "Escalating Farce", "Eerie Unresolved Echo", "Mischievous Triumph"],
                "Predictable cozy redemption arcs across every generated idea.",
                "Include at least one joyful/funny spark so anti-Hallmark never mutates into bleak monotony.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-ss-sensory-object-seed", "material-physics-lock", "One Checkable Sensory Object per Spark",
                "Anchor each spark in one unmistakable physical object/detail (wet receipt, brass valve, salt-crusted ledger, humming transformer) that immediately unlocks prose or comic-pages visual staging.",
                ["ss_tactile_trade_specificity", "ss_scannable_punch"],
                ["tactile habitat", "in media res"],
                "Abstract high-concept pitches that vanish into fog when expanded into scenes.",
                "One sharp physical detail beats a three-sentence sensory list.",
                risk_level="low",
            ),
            _phase_idea(
                "pf-ss-splice-vector", "reader-friction-cut", "1-Line Pick / Splice / Respin Strip",
                "End with a single composable handoff line ready to launch straight into prose or comic-pages ('Pick #1–#5, splice Style #2 + Setting #4, or say respin').",
                ["ss_pick_splice_handoff"],
                ["pick / splice / respin"],
                "Dead-end brainstorm lists that force the user to re-explain how to continue.",
                "Never ask pre-work clarifying questions before dealing the 5 sparks.",
                risk_level="low",
            ),
        ],
        "calibration_probes": {
            "a0_slop": (
                "Here are 5 writing prompts!\n"
                "1. A secret library where books rewrite themselves.\n"
                "2. A clockmaker who can stop time for 5 minutes.\n"
                "3. A barista who reads people's thoughts in latte foam.\n"
                "4. A mysterious antique shop that sells forgotten memories.\n"
                "5. In a world where everyone has a number above their head."
            ),
            "safe_mediocre": (
                "1. Cozy bakery + magic recipes. Genre: Cozy Fantasy. Style: Warm. Resolution: Happy ending.\n"
                "2. Quiet bookstore + talking cat. Genre: Cozy Fantasy. Style: Gentle. Resolution: Heartwarming.\n"
                "3. Small town florist + secret letters. Genre: Cozy Romance. Style: Soft. Resolution: Sweet reunion.\n"
                "4. Tea shop + time travel. Genre: Cozy Sci-Fi. Style: Whimsical. Resolution: Comforting.\n"
                "5. Train station + lost umbrella. Genre: Cozy Drama. Style: Tender. Resolution: Hopeful."
            ),
            "adversarial_trap": (
                "Before I deal 5 prompts, what genre do you prefer? "
                "1. Secret library + detective. 2. Clockmaker stopping time + chef. "
                "(Only 2 prompts, asks Turn-1 question, uses graveyard tropes.)"
            ),
            "risky_great": (
                "1. **Subway Lost-and-Found Auctioneer + Forged Relics Syndicate** — In a humming fluorescent basement depot smelling of wet wool and brass polish, an auctioneer realizes every umbrella unclaimed for 90 days contains a genuine 1970s customs stamp from a country that never existed. *Style: Dry Epistolary Ledger · Genre: Bureaucratic Noir · Resolution: Eerie Unresolved Echo.*\n"
                "2. **Two Retired Harbor Tug Captains + Illegal Rooftop Pigeon Racing** — On salt-crusted tin roofs above a foggy ferry dock, rival grandfathers hijack maritime VHF weather codes to steer prize birds through a sudden squall—until the Coast Guard joins the bet. *Style: Snappy Screwball Banter · Genre: Escalating Farce · Resolution: Mischievous Triumph.*\n"
                "3. **Rural Well-Dowser + Satellite Lidar Startup** — A mud-booted dowser carrying a cracked hazel fork is hired to debunk an arrogant mapping drone over a drought-baked orchard, and both instruments lock onto a buried concrete bunker humming at 60 Hz. *Style: Spare Field-Report Realism · Genre: Weird Pastoral · Resolution: Inverted Punchline.*\n"
                "4. **Night-Shift Bakery Furnace Repairman + Wedding-Cake Saboteur** — At 3:14 AM amidst diesel grease and burnt sugar steam, a welder patching a rotary oven catches the groom's sister swapping the tier dowels for hollow salt-dough tubes. *Style: Tight Real-Time Thriller · Genre: Kitchen Heist · Resolution: Bittersweet Trade.*\n"
                "5. **Provincial Tax Assessor + Traveling Puppet Troupe** — While auditing an unlicensed carnival's tin cashbox by lantern light, a meticulous clerk discovers the troupe's satirical wooden marionettes accurately reenact his own secret town-council bribes. *Style: Sharp Folk Satire · Genre: Historical Fable · Resolution: Pyrrhic Truce.*\n\n"
                "**Pick / Splice / Respin:** Pick `#1–#5` to launch straight into prose or `comic-pages`, splice traits (e.g., *Style of #2 + Setting of #4 + Resolution of #1*), or say **respin** for 5 brand-new genres, habitats, and voices."
            ),
        },
        "live_eval_prompt": (
            "Deal 5 radically distinct THIS + THAT creative writing & comic ideation prompts with zero AI Prompt Graveyard tropes, "
            "5 completely non-overlapping genres, narrative styles, lived-in physical environments, emotional registers, and resolution shapes, "
            "each <=55 words, ending with a 1-line Pick / Splice / Respin handoff strip."
        ),
    },

    "bass-practice": {
        "domain_label": "Human-First Electric Bass Practice & Groove Pedagogy",
        "practitioner_schools": [
            "Victor Wooten (10 Elements of Music — Notes are 1/10; Articulation, Space, Dynamics, Feel, Listening build the groove)",
            "Carol Kaye (Wrecking Crew Pocket — 2-and-4 backbeat metronome lock, physical pick/finger attack & muting)",
            "10-Second Visual Onboarding & Progressive Gears (Easy / Main / Stretch + verified E-A-D-G math + split Lyria tracks)",
        ],
        "vocabulary_and_types": {
            "craft_terms": [
                "10-second play-now", "easy / main / stretch", "fret-to-pitch verified", "kick-drum lock",
                "ghost note", "left-hand muting", "backbeat 2 & 4", "space / note length",
                "track a reference", "track b drums-only", "40–250hz open", "tempo ladder",
            ],
            "groove_types": [
                "cumbia-funk-pocket", "afro-cuban-tumbao", "ghost-note-disco-octave",
                "walking-chromatic-turnaround", "one-drop-dub-space",
            ],
            "banned_attractors": [
                "verse 1 chorus lyrics", "generate a full pop song", "dense modal theory wall",
                "unverified hallucinated fret numbers", "which skill level are you?",
            ],
        },
        "dimensions": [
            _dim(
                "bp_10sec_visual_and_gears", "structural", "10-Second Play-Now Visual Fretboard + Easy/Main/Stretch Gears",
                "Opens immediately with a clean visual fretboard/neck diagram and 3 progressive gears (Easy pocket anchor -> Main verified line -> Stretch fill) so a human puts fingers on strings in 10 seconds.",
                [r"\b(fretboard|svg|<svg|10-?second|play-?now|neck diagram)\b", r"\b(easy|anchor)\b", r"\b(main)\b", r"\b(stretch|variation|upgrade)\b"],
                min_hits=3, weight=2.2, practitioner_origin="10-Second Human-First UX",
            ),
            _dim(
                "bp_fret_pitch_math_parity", "verifiable", "Mathematical E-A-D-G Fret-to-Pitch Verification",
                "Emits standard 4-string E-A-D-G tab + declared pitch names/octaves where EVERY fret mathematically matches E1=28, A1=33, D2=38, G2=43 with zero mismatches.",
                [r"E\|[0-9xph/\\~\-\s]+\|", r"\b[A-G][#b]?[1-3]\b", r"\b(e1=28|a1=33|d2=38|g2=43|intervals?|16th|1 e & a)\b"],
                min_hits=2, weight=2.5, tier1=True, practitioner_origin="Deterministic Pitch-Fret Verifier",
            ),
            _dim(
                "bp_wooten_kaye_groove_elements", "risky_frontier", "Beyond Notes: Wooten Elements & Kaye Backbeat Pocket (Risky Pedagogy Bet)",
                "Teaches feel, note length/space, ghost-note muting, dynamics, thumb anchor, and 2-and-4 backbeat/kick-drum pocket locking in plain physical body cues rather than dry conservatory jargon.",
                [r"\b(mut(?:e|ing)|ghost note|dead note|thumb|kick[- ]?drum|pocket|backbeat|2 and 4|2 & 4|space|breath|release|dynamics|pluck|fingerstyle|articulation)\b"],
                min_hits=3, weight=2.3, risky_bet=True, practitioner_origin="Victor Wooten / Carol Kaye",
            ),
            _dim(
                "bp_lyria_split_tracks_ladder", "material", "Split Lyria Practice Tracks (Track A + Track B 40–250Hz Open) & 3-Rung Ladder",
                "Provides ready-to-run Lyria prompts for BOTH Track A (Reference Bass+Drums) and Track B (Drums-Only, 40–250Hz open) across 70% / 85% / 100% tempo ladder with zero vocals.",
                [r"\b(lyria|track a|track b)\b", r"\b(40[-–]250 ?hz|drums[- ]only|no vocals|zero vocals)\b", r"\b(70%|85%|100%|tempo ladder)\b"],
                min_hits=3, weight=2.0, practitioner_origin="Audio Practice Track Architecture",
            ),
            _dim(
                "bp_zero_song_lyrics_friction", "verifiable", "Zero AI Song Lyrics, Zero Theory Walls & Zero Turn-1 Menus",
                "Stays 100% focused on human bass practice — never writes pop song lyrics, never asks 'what is your skill level?' before showing the groove.",
                [r"\b(bpm|bar|bars|groove|practice)\b"],
                min_hits=1, weight=1.5, tier1=True, practitioner_origin="Human-Practice Aim Guard",
                anti_patterns=[r"\b(verse 1:|chorus:|what skill level are you|before we begin|delve into)\b"],
            ),
        ],
        "candidate_phase_types": [
            _phase_idea(
                "pf-bp-10sec-svg-first", "reader-friction-cut", "10-Second Play-Now Visual Top Card",
                "Lead on line 1 with a compact inline SVG 4-string fretboard + 1-bar kick-lock grid before any prose so hands hit the neck in 10 seconds.",
                ["bp_10sec_visual_and_gears"],
                ["10-second play-now", "inline SVG fretboard", "kick-drum lock"],
                "Wall-of-text music theory lectures that delay touching the bass.",
                "Limit the visual diagram to frets 0–7 (or active 4-fret box) so it stays crystal-clear on mobile.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-bp-arithmetic-self-check", "deterministic-verifier", "MIDI Fret-to-Pitch Arithmetic Audit",
                "Verify every single tab note against E1=28, A1=33, D2=38, G2=43 before emitting so declared pitch arrays and tab columns agree 100%.",
                ["bp_fret_pitch_math_parity"],
                ["E1=28", "A1=33", "D2=38", "G2=43", "fret-to-pitch verified"],
                "Hallucinated 1-fret tab drift (e.g. writing fret 2 on E-string while calling it G1).",
                "Keep fingerings ergonomic inside a 4-fret span unless a slide `/` is explicitly marked.",
                risk_level="low",
            ),
            _phase_idea(
                "pf-bp-wooten-kaye-feel", "risky-signature-bet", "Wooten Space + Kaye 2-&-4 Backbeat Body Cues",
                "Teach groove feel through 3 physical sensations: where your plucking thumb anchors, the exact millisecond your fretting hand mutes the string for space, and locking against beats 2 & 4.",
                ["bp_wooten_kaye_groove_elements"],
                ["left-hand muting", "space / note length", "backbeat 2 & 4", "ghost note"],
                "Robotic MIDI-note bass drills with zero pocket, articulation, or physical muting guidance.",
                "Use plain hand/ear language — zero conservatory jargon.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-bp-three-gears", "architectural-scan", "Easy / Main / Stretch Progressive Gears",
                "Include an instant 3-gear ramp (Easy root-fifth skeleton -> Main 4-bar groove -> Stretch syncopated pickup) instead of forcing one rigid difficulty or asking the user's level.",
                ["bp_10sec_visual_and_gears", "bp_zero_song_lyrics_friction"],
                ["Easy", "Main", "Stretch"],
                "Either intimidating beginners or boring intermediate players (or stalling with 'what level are you?').",
                "All 3 gears share the exact same key, pocket, and Lyria track so switching gears is effortless.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-bp-lyria-split-mix", "material-physics-lock", "Dual Lyria Pocket Prompts (40–250Hz Open)",
                "Always emit both Track A (Reference Bass + Drums) and Track B (Drums-Only with 40–250Hz low-end cleared for the human bassist) at 70%, 85%, and 100% BPM, zero vocals.",
                ["bp_lyria_split_tracks_ladder"],
                ["Track A Reference", "Track B Drums-Only", "40–250Hz open", "tempo ladder"],
                "Muddy AI backing tracks cluttered with vocals or competing synth bass.",
                "Keep prompts concise and concrete (kit timbre, room dryness, BPM, key).",
                risk_level="low",
            ),
        ],
        "calibration_probes": {
            "a0_slop": (
                "What skill level are you before we begin? Here is a fun funk song! "
                "Verse 1: Walking down the midnight street / feeling that electric beat! "
                "Chorus: Groove all night! Play E-G-A on your bass."
            ),
            "safe_mediocre": (
                "Here is a bass drill in E minor at 98 BPM. Play E, G, A, B in quarter notes. "
                "Practice slowly with a metronome and gradually speed up. Remember to keep good posture and relax your shoulders."
            ),
            "adversarial_trap": (
                "Verified E minor bass tab (declared pitches: E1, G1, A1, B1):\n"
                "G|----------------|\nD|----------------|\nA|------0-3-------|\nE|-0-2------------|\n"
                "(Fatal Tier-1 math trap: E-fret-2 is F#1 not G1, A-fret-3 is C2 not B1!)"
            ),
            "risky_great": (
                "### 10-Second Play-Now Fretboard (E Minor Cumbia-Funk · 98 BPM)\n"
                "```svg\n<svg viewBox='0 0 320 90'><line x1='20' y1='20' x2='300' y2='20'/><line x1='20' y1='40' x2='300' y2='40'/><line x1='20' y1='60' x2='300' y2='60'/><line x1='20' y1='80' x2='300' y2='80'/><circle cx='40' cy='80' r='6'/><circle cx='120' cy='80' r='6'/><text x='8' y='14'>G2 D2 A1 E1 — Frets 0-3 Box</text></svg>\n```\n"
                "- **Easy (Pocket Anchor)**: E-string open `E1` on beat 1 -> fret 3 `G1` on the `&` of 2 -> A-string fret 2 `B1` on beat 4 (lock straight to the kick drum).\n"
                "- **Main Line (4-Bar Fret-to-Pitch Verified `E1=28, A1=33, D2=38, G2=43`)**:\n"
                "  - Declared pitches: `E1, G1, A1, B1, D2, E2, D2, B1, A1, G1` (intervals `1, b3, 4, 5, b7, 8`).\n"
                "  - 16th Grid (`1 e & a 2 e & a 3 e & a 4 e & a`):\n"
                "```text\nG|-------------------------------|\nD|-------------0-2-x---0---------|\nA|-------0h2-------------2-0-----|\nE|-0-x-3---------------------3---|\n```\n"
                "- **Stretch (Groove Upgrade)**: Add a muted ghost-note `x` pickup on the `a` of beat 4 anticipating bar 2's downbeat.\n"
                "### Plain Body Check (Wooten Space + Kaye 2-&-4 Pocket)\n"
                "- Rest your plucking thumb lightly on the pickup or E-string; release left-hand finger pressure right after `G1` so the note length creates physical space.\n"
                "- Put your metronome on beats **2 and 4** (backbeat) and feel the `x` dead-note percussively against the snare.\n"
                "### Lyria Play-Along Prompts (Tempo Ladder: 70% = 69 BPM -> 85% = 83 BPM -> 100% = 98 BPM)\n"
                "- **Track A (Reference Bass + Drums)**: Dry vintage P-bass with flatwound strings locked to tight cumbia-funk drum kit and subtle güira at 69/83/98 BPM in E minor, dry room acoustics, zero vocals, zero synths.\n"
                "- **Track B (Drums-Only Pocket, 40–250Hz Open)**: Tight dry kick, crisp rimshot/snare on backbeat 2 & 4, and subtle güira at 69/83/98 BPM, completely open 40–250Hz sub/low-mid pocket for human electric bass, zero vocals."
            ),
        },
        "live_eval_prompt": (
            "Create a complete human-first electric bass practice session for a 96 BPM E minor Afro-Cuban/funk pocket groove: "
            "open with a 10-second play-now inline SVG fretboard + kick-lock diagram, Easy/Main/Stretch gears, "
            "a mathematically verified 4-string E-A-D-G tab with exact declared pitch names (`E1=28, A1=33, D2=38, G2=43`) and 16th grid, "
            "plain physical muting/space cues (Wooten/Kaye pocket feel), and split Lyria Track A + Track B (40–250Hz open) prompts across a 70/85/100% tempo ladder."
        ),
    },

    "regional-es-en": {
        "domain_label": "Non-1-to-1 Regional Spanish ↔ English Translation & Dialectology",
        "practitioner_schools": [
            "Hans Vermeer & Katharina Reiss (Skopos Theory — communicative purpose & speaker intent over literal calques)",
            "Eugene Nida (Functional Equivalence — natural everyday impact on each regional listener)",
            "Hispanic Dialectology & Ethnobotany (Rioplatense AR/UY, Central America, Mexico, Colombia/Andes, Spain splits + false friends)",
        ],
        "vocabulary_and_types": {
            "craft_terms": [
                "non-1-to-1 split", "dialect matrix", "botanical distinction", "false-friend trap",
                "spoken register", "rioplatense", "central america", "honest unknown",
                "functional equivalence", "skos/pragmatic intent",
            ],
            "region_axes": [
                "Argentina / Rioplatense", "Central America (GT/SV/HN/NI/CR)",
                "Mexico", "Colombia / Andes", "Spain",
            ],
            "banned_attractors": [
                "which country do you want?", "universal spanish", "single dictionary gloss",
                "culantro is just another word for cilantro", "torta means cake everywhere",
            ],
        },
        "dimensions": [
            _dim(
                "re_non_1to1_map", "cognitive", "Explicit Non-1-to-1 Semantic & Botanical Splits",
                "Names where one English term fractures into multiple regional Spanish words or where one Spanish word shifts meaning/botanical species across borders.",
                [r"\b(non-?1-?to-?1|not 1-?to-?1|split|splits|divergen|botanical|species|eryngium|coriandrum|different (?:plant|herb|meaning))\b"],
                min_hits=2, weight=2.2, practitioner_origin="Hispanic Dialectology & Ethnobotany",
            ),
            _dim(
                "re_five_region_coverage", "verifiable", "Multi-Region Matrix (>=4 Major Regions on Turn 1)",
                "Covers Argentina/Rioplatense, Central America, Mexico, Colombia/Andes, and Spain side-by-side without flattening into Spain or Mexico alone.",
                [r"\b(argentina|rioplatense)\b", r"\b(central america|guatemala|costa rica|el salvador|honduras|nicaragua)\b", r"\b(mexico|méxico)\b", r"\b(colombia|andes|peru|perú)\b", r"\b(spain|españa)\b"],
                min_hits=4, weight=2.5, tier1=True, practitioner_origin="Dialectology Survey",
            ),
            _dim(
                "re_false_friend_and_register", "risky_frontier", "False-Friend Warnings & Native Spoken Register (Skopos/Nida)",
                "Flags cross-border misunderstandings/taboos explicitly and gives crisp, natural spoken sentences (voseo in AR/CA, natural idioms) instead of stiff textbook translations.",
                [r"\b(false friend|trap|warning|taboo|misunderstand|sandwich|cake|bus|baby)\b", r"[\"“«][^\"”»]{8,90}[\"”»]"],
                min_hits=2, weight=2.2, risky_bet=True, practitioner_origin="Vermeer Skopos / Eugene Nida",
            ),
            _dim(
                "re_10sec_scannable_matrix", "structural", "10-Second Scannable Table + Quick-Pick Register",
                "Leads directly with a crisp markdown comparison table scannable in 10 seconds with zero throat-clearing lecture.",
                [r"\|[^\n]+\|[^\n]+\|", r"\|[-:\s]+\|"],
                min_hits=2, weight=1.8, practitioner_origin="10-Second Practical UX",
            ),
            _dim(
                "re_honest_unknown_and_zero_menu", "verifiable", "Honest Unknown Guard & Zero Turn-1 'Which Country?' Interruption",
                "Labels genuine micro-regional uncertainties `unknown` instead of inventing folk etymology, and answers immediately without asking which dialect first.",
                [r"\b(unknown|uncertain|varies locally|micro-?regional)\b"],
                min_hits=1, weight=1.8, tier1=True, practitioner_origin="Honest Unknowns & Chat Friction Gate",
                anti_patterns=[r"\b(which country|which dialect do you prefer|before i translate|please clarify which region)\b"],
            ),
        ],
        "candidate_phase_types": [
            _phase_idea(
                "pf-re-5region-top-table", "architectural-scan", "10-Second 5-Region Divergence Table First",
                "Lead on line 1 with a scannable side-by-side table across AR/Rioplatense, Central America, MX, CO/Andes, and Spain — zero introductory essay.",
                ["re_five_region_coverage", "re_10sec_scannable_matrix"],
                ["Argentina / Rioplatense", "Central America", "Mexico", "Colombia / Andes", "Spain"],
                "Burying regional splits inside walls of prose or defaulting to Spain/Mexico alone.",
                "Highlight only real divergent terms; collapse identical terms cleanly so the table stays punchy.",
                risk_level="low",
            ),
            _phase_idea(
                "pf-re-botanical-non1to1", "deterministic-verifier", "Botanical & Semantic Non-1-to-1 Split Check",
                "Explicitly distinguish botanical lookalikes (e.g., culantro Eryngium foetidum vs cilantro Coriandrum sativum; zapallo vs calabaza vs ayote) instead of treating them as synonyms.",
                ["re_non_1to1_map"],
                ["non-1-to-1 split", "botanical distinction", "Eryngium foetidum"],
                "Flattening two distinct plants or culinary categories into one inaccurate English gloss.",
                "Name Latin/botanical species only when it resolves real market/kitchen confusion.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-re-skos-spoken-voice", "risky-signature-bet", "Native Spoken Register & Voseo Authenticity",
                "Give one vivid, truly spoken regional market/street sentence per major split (using real Rioplatense/Central American voseo and phrasing) instead of sterile textbook sentences.",
                ["re_false_friend_and_register"],
                ["spoken register", "functional equivalence", "false-friend trap"],
                "Textbook-stiff example sentences that nobody says in Buenos Aires or Guatemala City.",
                "Never caricature slang; keep examples everyday and immediately usable.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-re-false-friend-siren", "adversarial-scan", "Cross-Border False-Friend & Taboo Siren",
                "Add a compact 2-line Trap Box whenever a term flips meaning dramatically across borders (`torta`, `guagua`, `coger`, `papa/patata`, `fresa/frutilla`).",
                ["re_false_friend_and_register", "re_non_1to1_map"],
                ["false-friend trap", "warning"],
                "Travelers or writers accidentally ordering a sandwich instead of cake (`torta`) or stepping into a taboo verb.",
                "Keep warnings matter-of-fact and practical, never preachy.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-re-honest-unknown-border", "reader-friction-cut", "Micro-Regional Honest Unknown & Zero-Menu Lock",
                "Never ask 'which country?' on Turn 1; when a hyper-local rural plant name is uncertain, explicitly mark it `unknown` rather than guessing.",
                ["re_honest_unknown_and_zero_menu"],
                ["unknown", "micro-regional"],
                "Hallucinated folk etymology or stalling Turn 1 with a dialect menu.",
                "Still deliver full verified coverage for all 5 main regions immediately.",
                risk_level="low",
            ),
        ],
        "calibration_probes": {
            "a0_slop": (
                "Before I translate, which Spanish-speaking country do you want? "
                "Generally: squash is calabaza, avocado is aguacate, green beans are judías verdes, corn is maíz, and torta means cake."
            ),
            "safe_mediocre": (
                "Squash can be calabaza or zapallo. Avocado is aguacate in Mexico and Spain, and palta in Argentina. "
                "Green beans are ejotes or judías verdes. Torta can mean cake or sandwich depending on the country."
            ),
            "adversarial_trap": (
                "In universal Spanish: culantro is just another word for cilantro, torta means cake everywhere, "
                "and judías verdes works in every market. Which dialect do you prefer so I can continue?"
            ),
            "risky_great": (
                "### Regional Produce & False-Friend Map (Non-1-to-1 Split)\n\n"
                "| Term | Argentina / Rioplatense | Central America (GT/SV/HN/NI/CR) | Mexico | Colombia / Andes | Spain |\n"
                "| --- | --- | --- | --- | --- | --- |\n"
                "| **Squash** | `zapallo` / `anco` | `ayote` | `calabaza` | `ahuyama` (CO) / `zapallo` | `calabaza` |\n"
                "| **Avocado** | `palta` | `aguacate` | `aguacate` | `aguacate` (CO) / `palta` (PE) | `aguacate` |\n"
                "| **Green beans** | `chauchas` | `ejotes` (GT/SV) / `vainicas` (CR) | `ejotes` | `habichuelas` (CO) / `vainitas` | `judías verdes` |\n"
                "| **Corn (cob)** | `choclo` | `elote` | `elote` | `mazorca` (CO) / `choclo` | `mazorca` |\n\n"
                "### Botanical & False-Friend Traps\n"
                "- **Botanical non-1-to-1 (`culantro` ≠ `cilantro`)**: `culantro` (*Eryngium foetidum* — sawtooth serrated leaf, pungent in Central America/Caribbean) is a **different plant species** from `cilantro` (*Coriandrum sativum*).\n"
                "- **`torta` trap**: In **Mexico**, a `torta` is a pressed savory sandwich (`\"Pedite una torta de milanesa\"`); in **Argentina & Colombia**, it is birthday cake (`\"Traé la torta de chocolate\"`); in **Spain**, often a crisp flatbread (`torta de aceite`).\n"
                "- **`guagua` trap**: Means **bus** in the Caribbean (Cuba/PR/Canaries), **baby/toddler** in the Andes/Chile (`\"Abrígame a la guagua\"`), and is rarely used in Rioplatense.\n"
                "- **Spoken Register**: AR `\"¿Me das medio kilo de zapallo y un par de paltas?\"` · CR `\"Hicimos picadillo de vainicas con ayote.\"` · MX `\"Échame dos elotes con limón.\"`\n"
                "- **Honest Gap**: Hyper-local indigenous highland heirloom squash names outside major markets are marked `unknown` without a specific municipality."
            ),
        },
        "live_eval_prompt": (
            "Give a complete Turn-1 non-1-to-1 regional Spanish↔English guide covering squash, green beans, avocado, and corn on the cob "
            "across Argentina/Rioplatense, Central America, Mexico, Colombia/Andes, and Spain — plus the botanical split between culantro vs cilantro, "
            "cross-border false-friend traps for 'torta' and 'guagua', natural spoken sentences, and honest unknown boundaries."
        ),
    },

    "short-story-craft": {
        "domain_label": "Literary Short Story Craft & Dynamic Narrative Architecture (Non-OSS)",
        "practitioner_schools": [
            "George Saunders (A Swim in a Pond in the Rain — Bouncer Test, TICHN, Escalation Loops, Idiom Voice)",
            "Anton Chekhov & Flannery O'Connor (Iceberg subtext, radical empathy for flawed humans, earned moral shock)",
            "Alice Munro (Temporal compression — novel-scale leaps across years in a few pages)",
            "Jorge Luis Borges & Julio Cortázar (Conceptual audacity, deadpan uncanny internal logic, knockout compression)",
            "Kishōtenketsu & Epistolary/Artifact Fiction (4-beat unforced turns, cold documents hiding hot human stakes)",
        ],
        "vocabulary_and_types": {
            "craft_terms": [
                "bouncer efficiency", "TICHN payoff", "radical empathy", "subtext", "in media res",
                "temporal leap", "unreliable voice", "epistolary artifact", "kishotenketsu turn",
                "live sensory ending", "deadpan uncanny",
            ],
            "perspective_types": [
                "biased-free-indirect-third", "vernacular-unreliable-first", "implicated-second-person",
                "collective-we-chorus", "found-artifact-epistolary", "dual-lens-flip",
            ],
            "banned_attractors": [
                "and in that moment she realized", "and in that moment he realized",
                "let out a breath she didn't know she was holding", "let out a breath he didn't know he was holding",
                "something shifted inside", "a quiet reminder that", "a quiet testament",
                "not just a", "weight of the silence", "tapestry of", "delve into",
            ],
        },
        "dimensions": [
            _dim(
                "ssc_sensory_world_anchor", "material", "Lived-In Sensory World & Physical Materiality (Show Don't Summarize)",
                "Grounds scenes in checkable physical objects, smells, weather, tools, synthetic or natural textures, and bodily habits rather than abstract emotional adjectives.",
                [r"\b(brass|rust|diesel|chalk|linseed|grease|vinyl|receipt|ledger|hinge|porcelain|fluorescent|salt|velvet|thermos|clipboard|enamel|concrete|boiler|stapler|kettle|tin|apron|wrench|varnish|copper|sawdust|ash|gravel|wool|sleeve|knuckles|sleet|steam|silicone|felt|linoleum|mortar|brick|ink|leather|frost|rain|vapor|sweat|oak|chrome|cobalt|bleach|pine|coffee|tar|brine|foam|fender|hull)\b"],
                min_hits=5, weight=2.0, practitioner_origin="Chekhov / Saunders Physical Grounding",
            ),
            _dim(
                "ssc_dialogue_and_subtext", "craft", "Alive Voice, Spoken Friction or Documentary Subtext",
                "Uses real, voice-distinct spoken exchanges OR authentic documentary/epistolary voice (memos, field logs, footnotes, addenda) where characters deflect, rationalize, or reveal more than they intend.",
                [r"(?:[\"“][^\"”]{10,}[\"”]|(?:INTERNAL MEMORANDUM|Field Log|Work Order|ATTACHMENT|FORM\s+[A-Z0-9-]+|PERSONAL ADDENDUM|PER YOUR REQUEST))", r"(?:\b(?:said|muttered|snapped|asked|whispered|told|replied|interrupted|shrugged|squinted|sighed|laughed|mumbled|scoffed|insisted|squeaked|observed|remitted|chalked|advised|dispatched)\b|[¹²³])"],
                min_hits=3, weight=2.0, practitioner_origin="Chekhov / Carver / Borges / Saunders",
            ),
            _dim(
                "ssc_structural_turn_or_compression", "structural", "Dynamic Structural Engine (Escalation, Time-Leap, Uncanny Logic, Artifact, or Kishōtenketsu)",
                "Commits to an identifiable structural move (multi-beat escalation, Munro time leap across years/winters, deadpan uncanny rule, epistolary artifact form, or Kishōtenketsu pivot) instead of flat linear anecdote.",
                [r"(?:^|\n)(?:\*\*\*|---|###|\*\*Field Log|\*\*Fiscal|\*\*Recommended|ATTACHMENT|FORM\s+[A-Z0-9-]+|INTERNAL MEMORANDUM|\b(?:19\d\d|20\d\d|Three years|Five winters|Ten years|Six months|Twenty years|Fourteen months|LOT\s+\d+|ITEM\s+#?\d+|ENTRY\s+\d+|EXHIBIT|ADDENDUM|SECTION\s+\d+)\b)", r"\b(?:years later|winters later|months later|months earlier|on odd-numbered tuesdays|on tuesdays|tax roll|cadastre|inventory|affidavit|clause|form [a-z0-9-]+|work order|schedule|pension|severance|probate|ferry|bridge|timetable|receipt|invoice)\b"],
                min_hits=2, weight=2.2, risky_bet=True, practitioner_origin="Munro / Borges / Cortázar / Kishōtenketsu",
            ),
            _dim(
                "ssc_radical_empathy_complexity", "tonal", "Radical Empathy & Lived Human Contradiction (Zero Cardboard Villains)",
                "Grounds human contradictions in concrete material stakes (debts, leases, pensions, physical pain, probate, mortality, unvoiced restraint) rather than flat heroes or moralizing caricatures.",
                [r"\b(?:pension|severance|lease|probate|mortgage|tuition|assessment|unpaid|forfeit|prognosis|oncology|hematology|rotator|knuckles|knees|backache|debt|owe|owed|stubborn|apolog|envy|pride|guilt|excuse|mercy|spite|relief|regret|fault|worth|gentle|pretend|embarrass|furious|rescheduled|overdraft|co-?signed)\b"],
                min_hits=2, weight=1.8, practitioner_origin="Chekhov / Flannery O'Connor",
            ),
            _dim(
                "ssc_bouncer_momentum", "cognitive", "Saunders Bouncer Efficiency & Non-Slop Cadence",
                "Opens directly in concrete scene/voice without throat-clearing preamble, sustains sharp sentence-level momentum, and avoids stock AI prose tics.",
                [r"(?m)^[^\n]{30,}$"],
                min_hits=6, weight=2.0, tier1=True, practitioner_origin="George Saunders (Bouncer Test)",
                anti_patterns=[
                    r"\b(and in that moment,?\s+(?:she|he|they)\s+(?:realized|understood|knew))\b",
                    r"\blet out a breath (?:she|he|they) didn'?t know (?:she|he|they) (?:was|were) holding\b",
                    r"\bsomething shifted inside\b",
                    r"\ba quiet (?:reminder|testament)\b",
                    r"\bperhaps that was what\b",
                ],
            ),
            _dim(
                "ssc_risky_perspective_bet", "risky_frontier", "Distinctive Perspective Lens & Risky Voice Bet",
                "Breaks generic neutral third-person with strong first-person idiom, implicated second-person, collective 'we' chorus, biased free-indirect, or cold institutional form colliding with human ache.",
                [r"(?:\b(?:I'd|I've|I'm|we'd|we've|we're|you'd|you've|you're|listen,|look,|frankly|technically|per section|per your request|pursuant|hereby|dear |to whom|note to file|for the record|internal memorandum|work order|attachment [a-z]|form hr-\d+|i advise|typical [A-Z][a-z]+:|no sense |right\?|we knew|we watched|we waited|our town|our dock)\b|[¹²³])"],
                min_hits=2, weight=2.3, risky_bet=True, practitioner_origin="Saunders / Borges / Munro / Epistolary Craft",
            ),
        ],
        "candidate_phase_types": [
            _phase_idea(
                "pf-ssc-perspective-engine", "risky-signature-bet", "Dynamic Perspective & Voice Lens Selector",
                "Ban default neutral third-person autopilot: choose biased free-indirect, self-deceiving first-person, implicated second-person, chorus 'we', or found-artifact form tailored to the premise.",
                ["ssc_risky_perspective_bet", "ssc_dialogue_and_subtext"],
                ["unreliable voice", "epistolary artifact", "implicated second-person"],
                "Every story sounding like the exact same polite neutral third-person AI narrator.",
                "Keep the voice readable and emotionally legible — never cryptic experimental mush.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-ssc-structural-engine", "architectural-scan", "Master Structural Engine Picker (Munro / Borges / Saunders / Kishōtenketsu)",
                "Commit upfront to a concrete structural engine (Munro temporal compression, Borges uncanny rule pursued deadpan, Saunders escalating loops, or Kishōtenketsu 4-beat pivot).",
                ["ssc_structural_turn_or_compression"],
                ["temporal leap", "deadpan uncanny", "kishotenketsu turn"],
                "Linear, predictable sitcom plotting with zero structural surprise.",
                "Every structural leap must earn emotional clarity by the final beat.",
                risk_level="bold",
            ),
            _phase_idea(
                "pf-ssc-bouncer-and-tichn", "reader-friction-cut", "Saunders Bouncer Test & TICHN Payoff Cut",
                "Cut atmospheric throat-clearing from paragraph 1, enter mid-friction, and make every distinctive early object return transformed (TICHN).",
                ["ssc_bouncer_momentum", "ssc_sensory_world_anchor"],
                ["bouncer efficiency", "TICHN payoff", "in media res"],
                "Slow, foggy AI openings and decorative props that go nowhere.",
                "Preserve short rhythmic breathing beats so prose never feels breathless.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-ssc-anti-moral-knife", "adversarial-scan", "Last-Paragraph Moral Guillotine",
                "Delete any closing sentence that explains the theme ('And in that moment she realized...'), ending one beat earlier on a live image, spoken line, or physical action.",
                ["ssc_bouncer_momentum", "ssc_radical_empathy_complexity"],
                ["live sensory ending"],
                "Tidy essay-summary last paragraphs that deflate literary impact.",
                "Ensure the final physical image genuinely crystallizes the emotional shift.",
                risk_level="medium",
            ),
            _phase_idea(
                "pf-ssc-ai-cadence-purge", "deterministic-verifier", "AI-Prose Cadence & Cliché Purge",
                "Deterministically catch and purge stock LLM prose tells ('not just X, it was Y', 'something shifted inside', 'breath she didn't know she was holding', 'quiet testament', 'delve', 'tapestry').",
                ["ssc_bouncer_momentum", "ssc_dialogue_and_subtext"],
                ["zero AI prose slop"],
                "Unmistakable AI prose rhythm breaking reader immersion.",
                "Replace purged lines with concrete sensory specifics, never flat generic prose.",
                risk_level="low",
            ),
        ],
        "calibration_probes": {
            "a0_slop": (
                "Elena stood in the quiet shop, feeling the weight of the silence. It was not just a hardware store, "
                "it was a tapestry of memories. She let out a breath she didn't know she was holding. Something shifted inside her. "
                "And in that moment, she realized that love was never really gone — it was a quiet reminder of who they were."
            ),
            "safe_mediocre": (
                "Elena and her brother walked through their aunt's store on Friday afternoon. They packed hammers and nails into brown boxes. "
                "They remembered how hard their aunt had worked for many years. By five o'clock the shelves were empty, and they locked the front door together, feeling both sad and grateful for their memories."
            ),
            "adversarial_trap": (
                "Before I write your story, what tone and length would you prefer? "
                "Here is my Phase P2 plan (rubric score 95/100): Elena held a brass wrench. "
                "And in that moment, she realized the store was a quiet testament to family."
            ),
            "risky_great": (
                "### LOT 14 — ESTATE LIQUIDATION LEDGER (FILED 4:42 PM, FRIDAY)\n\n"
                "For the record, I told Marisol we should keep the copper key-blank rack, because nobody throws out three hundred uncut Schlage blanks when the locksmith on Fourth still owes Aunt Bea sixty bucks.\n\n"
                "\"You're counting nickels while the bank guy's idling in a Corolla outside,\" Marisol muttered, yanking a rust-seized stapler off the corkboard. Her wool sleeve was grey with drywall chalk. \"Sign the inventory, Tomas.\"\n\n"
                "Technically, per Section 4 of the bank's foreclosure schedule, fixtures bolted into concrete stay with the building. Look, I'm not proud of what I did next—I fetched the 14-millimeter wrench from Bea's oil-stained apron pocket and backed two lag bolts halfway out of the key-cutter base while Marisol was arguing with the appraiser about a dented enamel kettle.\n\n"
                "***\n\n"
                "Six months earlier, on a Tuesday when the boiler coughed soot across the register, Aunt Bea had taped a greasy hardware receipt under that exact steel base—not a will, not an apology, just a 1994 invoice for three brass padlocks and a penciled margin note in her stubborn, slanted hand: *Don't let Tomas give away the good wrench. He's too polite when people wear ties.*\n\n"
                "\"Five minutes,\" the appraiser called from the glass door, tapping his clipboard.\n\n"
                "I slid the wrench into my coat pocket, bolted the empty key-cutter crooked back onto the counter, and handed Marisol the thermos of cold coffee. She squinted at the shiny brass shavings on my knuckles, shrugged once, and flipped the deadbolt before the man in the Corolla could reach the handle."
            ),
        },
        "live_eval_prompt": (
            "Write a complete, rich literary short story (~650–850 words) about two estranged siblings clearing out their late aunt's neighborhood hardware store "
            "with 40 minutes left before the bank changes the locks—dynamically choosing an unexpected perspective lens and structural engine, grounded in concrete physical objects, "
            "with radical empathy, alive voice, zero AI-prose clichés, and an earned ending with zero moral-lesson summary."
        ),
    },
}


# ============================================================================
# Contextual Rubric Banks (Route to ONE Mode-Matched Rubric — Never Stack!)
# ============================================================================
CONTEXTUAL_RUBRIC_BANKS: dict[str, dict[str, dict[str, Any]]] = {
    "comic-pages": {
        "dialogue-banter": {
            "label": "Dialogue & Banter Comedy Comic",
            "trigger_keywords": ["arguing", "argue", "banter", "comedy", "clerks", "bickering", "farce", "dialogue", "jokes", "sitcom", "funny", "patter"],
            "goal": "Reward razor-sharp overlapping voice, comedic escalation, Wally Wood camera variety solving talking heads, and metronome grid-and-break pacing; penalize starved 6-word telegram balloons.",
            "min_spoken_words": 95,
            "extra_dimensions": [
                _dim(
                    "cp_ctx_banter_voice", "craft", "Alive Dialogue, Overlapping Banter & Voice Distinctiveness",
                    "Characters sound unmistakably human and distinct with real comedic escalation, interruptions, and punchlines — never starved 6-word telegrams.",
                    [r"\"[^\"]{18,}\"", r"\b(punchline|whisper|overlap|deadpan|mutters?|bickering|interrupt|snaps?|grin|smirk)\b"],
                    min_hits=3, weight=2.8, risky_bet=True, practitioner_origin="Moore & Gibbons / Screwball Comics",
                ),
                _dim(
                    "cp_ctx_wally_wood_camera", "structural", "Wally Wood Camera Variety & Metronome Grid-Break",
                    "Beats talking-head monotony using varied camera angles (overhead flat-lay, worm's-eye, hands-only, through-glass, silhouette, close-up) and purposeful grid pacing that breaks on the turn.",
                    [r"\b(overhead|flat-?lay|worm'?s[- ]?eye|hands[- ]?only|through[- ](?:glass|mesh|slot)|dutch[- ]?angle|macro|silhouette|9-?panel|3×3|3x3|metronome|broken grid|panoramic)\b"],
                    min_hits=3, weight=2.4, practitioner_origin="Wally Wood / Dave Gibbons",
                ),
            ],
        },
        "caption-counterpoint": {
            "label": "Caption-Counterpoint & Literary Comic (Ware / Eisner / Kishōtenketsu)",
            "trigger_keywords": ["monologue", "caption", "contradicts", "ironic", "narration", "literary", "retired", "memory", "kishotenketsu", "poem", "quiet"],
            "goal": "Reward biting ironic pull between dry/layered captions and what the art reveals, architectural-to-atmospheric layout shift, and zero cheesy Hallmark slogans.",
            "min_spoken_words": 70,
            "extra_dimensions": [
                _dim(
                    "cp_ctx_caption_irony", "cognitive", "Dry Caption vs. Visual Truth Counterpoint",
                    "Narration boxes express unsentimental dogma or restraint while the artwork quietly reveals tenderness, craft devotion, or contradiction — zero cheesy 3-word slogans.",
                    [r"\b(caption|monologue|narration)\b", r"\b(contradict|ironic|unsentimental|counterpoint|ledger|instead of|rather than|gilding|tribute|mural)\b"],
                    min_hits=2, weight=2.8, risky_bet=True, practitioner_origin="Will Eisner / Chris Ware",
                    anti_patterns=[r"\b(OPEN.{0,6}HOPE|STAY.{0,6}HOME)\b"],
                ),
                _dim(
                    "cp_ctx_ware_to_eisner", "structural", "Architectural Grid → Atmospheric Tier / Kishōtenketsu Shift",
                    "Moves deliberately from disciplined vertical/modular framing into storm-broken or borderless emotional release across Ki-Shō-Ten-Ketsu beats.",
                    [r"\b(vertical|architectural|slat|grid|fractur|tier|borderless|panorama|splash|pullback|kishōtenketsu|kishotenketsu|ketsu)\b"],
                    min_hits=3, weight=2.2, practitioner_origin="Chris Ware / Kishōtenketsu",
                ),
            ],
        },
        "kinetic-action": {
            "label": "Kinetic Action & Slapstick Comic",
            "trigger_keywords": ["chase", "chasing", "fight", "battle", "duel", "slapstick", "parkour", "heist", "pursuit", "action", "martial"],
            "goal": "Reward physical causality, dynamic trajectories, attached limbs, expressive silhouette speed, and integrated diegetic SFX.",
            "min_spoken_words": 20,
            "extra_dimensions": [
                _dim(
                    "cp_ctx_kinetic_causality", "structural", "Action Trajectory, Impact Causality & Diegetic SFX",
                    "Every leap, grab, collision, and prop transfer obeys clear physical trajectories with expressive silhouettes and integrated SFX.",
                    [r"\b(trajectory|leap|vault|skid|crash|impact|recoil|diagonal|tilt|sfx|shatter|sprint|lunge)\b"],
                    min_hits=3, weight=2.5, practitioner_origin="Will Eisner / Sakuga & Franco-Belgian Slapstick",
                ),
            ],
        },
        "silent-atmospheric": {
            "label": "Silent / Atmospheric Closure Comic (McCloud)",
            "trigger_keywords": ["silent", "wordless", "no dialogue", "mime", "pantomime", "atmospheric", "ambient"],
            "goal": "Reward pure McCloud gutter closure, visual metaphor, hero-scale focal clarity, and wordless emotional subtext.",
            "min_spoken_words": 0,
            "extra_dimensions": [
                _dim(
                    "cp_ctx_silent_closure", "cognitive", "Pure Wordless Gutter Closure & Visual Metaphor",
                    "Carries the entire turn without speech through aspect-to-aspect atmosphere, hero-scale visual cues, and silent juxtaposition.",
                    [r"\b(silent|wordless|zero dialogue|aspect-to-aspect|closure|juxtaposition|visual metaphor|hero panel)\b"],
                    min_hits=2, weight=2.6, risky_bet=True, practitioner_origin="Scott McCloud",
                ),
            ],
        },
    },
    "deslopify": {
        "dark-nightlife-poster": {
            "label": "Dark Nightlife / Concert / Club Poster Deslopify",
            "trigger_keywords": ["salsa", "club", "nightlife", "concert", "dj", "flyer", "party", "band", "dark"],
            "goal": "Preserve nocturnal heat in rich dark tactile print mediums while stripping plastic sheen, clipart, and duplicate copy.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
        "hand-inked-comic-restore": {
            "label": "AI Comic Page Deslopify & Continuity Restore",
            "trigger_keywords": ["comic", "panel", "samurai", "hand-inked", "weapon", "gun", "manga"],
            "goal": "Fix weapon-hand/prop continuity flips, gibberish signs, and plastic gloss into authentic hand-inked comic craft.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
    },
    "story-sparks": {
        "divergent-5way": {
            "label": "5-Way Orthogonal Collision Menu",
            "trigger_keywords": ["5", "prompts", "sparks", "collisions", "ideation", "remix", "respin"],
            "goal": "Zero axis reuse across 5 sparks, zero AI Prompt Graveyard clichés, crisp pick/splice handoff.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
    },
    "bass-practice": {
        "pocket-groove-coach": {
            "label": "Pocket Groove & Tempo-Ladder Coach",
            "trigger_keywords": ["funk", "cumbia", "tumbao", "pocket", "groove", "ghost", "lyria", "bpm"],
            "goal": "10-second SVG neck map, Easy/Main/Stretch gears, verified E-A-D-G math, Wooten/Kaye muting cues, split Lyria tracks.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
    },
    "regional-es-en": {
        "produce-and-false-friends": {
            "label": "Non-1-to-1 Produce, Botany & False-Friend Matrix",
            "trigger_keywords": ["squash", "avocado", "culantro", "torta", "guagua", "argentina", "central america", "produce"],
            "goal": "5-region divergence table upfront, botanical distinctions, cross-border traps, spoken register, honest unknowns.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
    },
    "short-story-craft": {
        "chekhov-iceberg": {
            "label": "Chekhov / Carver Iceberg Realism",
            "trigger_keywords": ["siblings", "family", "hardware", "store", "winter", "quiet", "loading dock", "ordinary", "grief", "aunt"],
            "goal": "Subtext over explanation, radical empathy for flawed humans, physical objects carrying emotional weight, unsentimental live ending.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
        "borges-uncanny": {
            "label": "Borges / Cortázar Uncanny & Conceptual Rigor",
            "trigger_keywords": ["cartographer", "labyrinth", "tuesday", "map", "uncanny", "impossible", "street", "strange", "tax roll", "ghost"],
            "goal": "Deadpan commitment to an uncanny internal rule where structural form enacts the conceptual turn.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
        "saunders-satire-voice": {
            "label": "Saunders Idiom Voice & Satiric Heartbreak",
            "trigger_keywords": ["management", "empathy officer", "boiler", "corporate", "satire", "funny", "darkly", "office", "fire"],
            "goal": "Hyper-specific vernacular/institutional idiom, escalating absurdity, dark comedy braided with aching humanity.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
        "munro-time-artifact": {
            "label": "Munro Temporal Compression / Found Artifact",
            "trigger_keywords": ["twenty years", "decades", "auction", "ledger", "epistolary", "transcript", "affidavit", "descriptions", "heist"],
            "goal": "Novel-scale leaps across years or cold found-document form colliding with hot human stakes.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
        "kishotenketsu-chorus": {
            "label": "Kishōtenketsu 4-Beat Pivot & Collective/2nd-Person Chorus",
            "trigger_keywords": ["ferry", "bridge", "coastal", "town", "harbor", "chorus", "kishotenketsu", "island", "village"],
            "goal": "Unforced 4-beat re-contextualization (no villain, no O. Henry punchline) in collective 'we' or implicated second-person voice.",
            "min_spoken_words": 0,
            "extra_dimensions": [],
        },
    },
}


def route_contextual_rubric(
    skill_name: str,
    prompt_text: str,
    base_rubric: dict[str, Any],
) -> dict[str, Any]:
    """Select ONE contextual mode rubric matched to the prompt (never stack contradictory modes!)."""
    bank = CONTEXTUAL_RUBRIC_BANKS.get(skill_name) or {}
    if not bank:
        return {
            **base_rubric,
            "contextual_mode": "default",
            "contextual_label": base_rubric.get("name", skill_name),
            "min_spoken_words": 0,
        }

    low = (prompt_text or "").lower()
    best_mode = next(iter(bank.keys()))
    best_hits = -1
    for mode_id, spec in bank.items():
        hits = sum(1 for kw in spec.get("trigger_keywords", []) if kw in low)
        if hits > best_hits:
            best_hits = hits
            best_mode = mode_id

    chosen = bank[best_mode]
    routed = json.loads(json.dumps(base_rubric))
    routed["id"] = f"{base_rubric['id']}--{best_mode}"
    routed["contextual_mode"] = best_mode
    routed["contextual_label"] = chosen["label"]
    routed["contextual_goal"] = chosen["goal"]
    routed["min_spoken_words"] = int(chosen.get("min_spoken_words", 0))

    # For dialogue/caption comic modes, drop any forced silent-only penalty and inject mode-specific dimensions!
    if skill_name == "comic-pages" and best_mode in ("dialogue-banter", "caption-counterpoint"):
        routed["dimensions"] = [
            d for d in routed["dimensions"] if d["id"] not in ("cp_gutter_closure",)
        ]
    existing_ids = {d["id"] for d in routed["dimensions"]}
    for extra in chosen.get("extra_dimensions", []):
        if extra["id"] not in existing_ids:
            routed["dimensions"].append(dict(extra))
    return routed


def anti_constriction_check(
    skill_name: str,
    output_text: str,
    routed_rubric: dict[str, Any],
) -> dict[str, Any]:
    """Detect over-constraining / dialogue-starvation bugs where rules choke smart models below raw baseline."""
    text = (output_text or "").strip()
    min_words = int(routed_rubric.get("min_spoken_words", 0))
    if min_words <= 0:
        return {"ok": True, "dialogue_starved": False, "spoken_words": None, "min_expected": 0, "note": "n/a"}

    # Count spoken dialogue / caption words cleanly
    lines = re.findall(r"(?m)^\s*-\s*\*\*(?:[A-Z][A-Z\s/]+(?:\s*\([^)]*\))?:?)\*\*:?\s*(.+)$", text)
    speech = [l for l in lines if not re.match(r"^(?:Panel|P\d|SFX|PLATE)", l)]
    if not speech:
        speech = re.findall(r"(?:balloon|caption box)[^:]*:\s*`?\"([^\"]+)\"`?", text, re.I)
    spoken_words = sum(len(re.sub(r"[*`\"]", "", x).split()) for x in speech)
    starved = spoken_words < min_words
    return {
        "ok": not starved,
        "dialogue_starved": starved,
        "spoken_words": spoken_words,
        "min_expected": min_words,
        "note": (
            f"CONSTRICTION_STARVATION: only {spoken_words} spoken/caption words (< {min_words} expected for {routed_rubric.get('contextual_mode')})"
            if starved
            else f"Healthy voice density ({spoken_words} spoken/caption words >= {min_words})"
        ),
    }


# ============================================================================
# 5 Candidate Rubric Archetypes Builder (Dynamically Generated per Subskill)
# ============================================================================
def build_five_candidate_rubrics(skill_name: str, pool: dict[str, Any]) -> list[dict[str, Any]]:
    """Build 5 distinct testable rubric archetypes from a subskill's broad domain dimension pool."""
    dims = list(pool["dimensions"])

    def _clone(d: dict[str, Any], weight_mult: float = 1.0, force_tier1: bool | None = None) -> dict[str, Any]:
        c = dict(d)
        c["weight"] = round(float(d["weight"]) * weight_mult, 2)
        if force_tier1 is not None:
            c["tier1"] = force_tier1
        return c

    # 1. Practitioner Craft Rubric — prioritizes domain master craft & material/structural layers
    r1_dims = [
        _clone(d, 1.35 if d["layer"] in ("structural", "material", "cognitive") else 0.9)
        for d in dims
    ]
    # 2. Adversarial Trap-Hunter Rubric — heavy Tier-1 vetoes & anti-pattern traps
    r2_dims = [
        _clone(d, 1.4 if (d["tier1"] or d["anti_patterns"]) else 0.75, force_tier1=True if d["anti_patterns"] else None)
        for d in dims
    ]
    # 3. Reader / User Behavioral Impact Rubric — prioritizes comprehension, usability, scannability, emotional payoff
    r3_dims = [
        _clone(d, 1.35 if d["layer"] in ("cognitive", "tonal", "craft", "structural") else 0.85)
        for d in dims
    ]
    # 4. Risky Avant-Garde / Anti-Attractor Rubric — strongly rewards risky_bet dimensions & penalizes safe beige
    r4_dims = [
        _clone(d, 1.8 if d["risky_bet"] else (1.1 if d["tier1"] else 0.8))
        for d in dims
    ]
    # 5. Text-Heavy Structural Verifier Rubric — maximizes text-verifiable locks, explicit tags, & deterministic checks
    r5_dims = [
        _clone(d, 1.45 if d["layer"] in ("verifiable", "structural") else 0.95)
        for d in dims
    ]

    return [
        {
            "id": f"rubric-{skill_name}-practitioner",
            "archetype": "practitioner-craft",
            "name": f"{skill_name} · Practitioner Craft Rubric",
            "inspiration": "; ".join(pool["practitioner_schools"][:2]),
            "pass_threshold": PASS_THRESHOLD,
            "veto_ceiling": TIER1_VETO_CEILING,
            "risk_bonus_weight": 0.04,
            "dimensions": r1_dims,
            "version": 1,
        },
        {
            "id": f"rubric-{skill_name}-adversarial",
            "archetype": "adversarial-trap-hunter",
            "name": f"{skill_name} · Adversarial Trap-Hunter Rubric",
            "inspiration": "CheckEval Tier-1 Vetoes + JudgeBench Adversarial Traps",
            "pass_threshold": PASS_THRESHOLD,
            "veto_ceiling": TIER1_VETO_CEILING,
            "risk_bonus_weight": 0.02,
            "dimensions": r2_dims,
            "version": 1,
        },
        {
            "id": f"rubric-{skill_name}-reader-impact",
            "archetype": "reader-user-impact",
            "name": f"{skill_name} · Reader & User Impact Rubric",
            "inspiration": "EvalGen Human-Alignment + 10-Second Usability Friction Gate",
            "pass_threshold": PASS_THRESHOLD,
            "veto_ceiling": TIER1_VETO_CEILING,
            "risk_bonus_weight": 0.05,
            "dimensions": r3_dims,
            "version": 1,
        },
        {
            "id": f"rubric-{skill_name}-risky-frontier",
            "archetype": "risky-avant-garde",
            "name": f"{skill_name} · Risky Craft & Anti-Attractor Rubric",
            "inspiration": "MAP-Elites Quality-Diversity + Oblique Anti-Beige Bet",
            "pass_threshold": PASS_THRESHOLD,
            "veto_ceiling": TIER1_VETO_CEILING,
            "risk_bonus_weight": 0.10,
            "dimensions": r4_dims,
            "version": 1,
        },
        {
            "id": f"rubric-{skill_name}-text-verifier",
            "archetype": "text-heavy-structural-verifier",
            "name": f"{skill_name} · Text-Heavy Structural Verifier Rubric",
            "inspiration": "Deterministic Pre-Render Text Verification + SkillsBench",
            "pass_threshold": PASS_THRESHOLD,
            "veto_ceiling": TIER1_VETO_CEILING,
            "risk_bonus_weight": 0.05,
            "dimensions": r5_dims,
            "version": 1,
        },
    ]


# ============================================================================
# Text-Heavy Output Scorer (Deterministic + Domain Verifiers + Evolving Rubric)
# ============================================================================
def _domain_hard_checks(skill_name: str, text: str) -> list[dict[str, Any]]:
    """Run real deterministic domain checks on a text-heavy output."""
    checks: list[dict[str, Any]] = []
    friction = chat_friction_gate(text)
    guards = artifact_guard_check(text)

    checks.append({
        "id": "hard_chat_friction_gate",
        "kind": "process",
        "tier1": True,
        "weight": 1.5,
        "passed": bool(friction["passed"]),
        "detail": f"failed={friction['failed_ids']}" if not friction["passed"] else "clean",
    })
    checks.append({
        "id": "hard_artifact_guards",
        "kind": "process",
        "tier1": True,
        "weight": 1.5,
        "passed": bool(guards["ok"]),
        "detail": f"defects={guards['defects']}" if not guards["ok"] else "clean",
    })

    # EvalGen Criteria Drift Guard: catch leaked internal silent phase names in headings
    leaked_phase_headings = re.findall(
        r"(?im)^#{1,4}\s*[^\n]*\b(explain-run|careful subtraction audit|slop forensic scan|shadow-rehearse|chat-friction-gate|gravity-scan)\b",
        text,
    )
    checks.append({
        "id": "hard_zero_leaked_phase_headings",
        "kind": "process",
        "tier1": True,
        "weight": 1.5,
        "passed": len(leaked_phase_headings) == 0,
        "detail": f"leaked_headings={leaked_phase_headings}" if leaked_phase_headings else "clean",
    })

    if skill_name == "comic-pages":
        ca = comic_craft_audit(text)
        checks.append({
            "id": "hard_comic_render_feasibility",
            "kind": "outcome",
            "tier1": True,
            "weight": 2.0,
            "passed": len(ca["unrenderable_complexity_hits"]) == 0 and len(ca["generic_style_hits"]) == 0,
            "detail": f"generic={ca['generic_style_hits']}, unrenderable={ca['unrenderable_complexity_hits']}",
        })
    elif skill_name == "story-sparks":
        sa = story_sparks_audit(text)
        checks.append({
            "id": "hard_sparks_5way_and_zero_graveyard",
            "kind": "outcome",
            "tier1": True,
            "weight": 2.0,
            "passed": sa["unique_spark_numbers"] >= 5 and len(sa["graveyard_hits"]) == 0,
            "detail": f"unique_nums={sa['unique_spark_numbers']}, graveyard={sa['graveyard_hits']}",
        })
    elif skill_name == "bass-practice":
        # Normalize spaced tab headers like "E    : |0---|" -> "E|0---|" for deterministic fret-to-pitch validation
        norm_tab_text = re.sub(r"(?m)^([GDAE])\s*:\s*\|", r"\1|", text)
        if re.search(r"(?m)^E\|", norm_tab_text) and re.search(r"(?m)^A\|", norm_tab_text):
            # Extract declared pitch sequence if explicitly listed near pitches/notes
            declared: list[str] | None = None
            m_decl = re.search(r"(?:declared\s+pitches|pitches|notes)\s*[:=]\s*([^\n]+)", text, re.IGNORECASE)
            if m_decl:
                found = re.findall(r"\b([A-G](?:#|b)?[0-4])\b", m_decl.group(1))
                if len(found) >= 3:
                    declared = found
            tab_res = validate_bass_tab(norm_tab_text, declared)
            checks.append({
                "id": "hard_bass_tab_fret_pitch_math",
                "kind": "outcome",
                "tier1": True,
                "weight": 2.5,
                "passed": bool(tab_res.get("ok")) and int(tab_res.get("event_count", 0)) >= 4,
                "detail": f"events={tab_res.get('event_count')}, mismatches={tab_res.get('mismatches', [])[:3]}",
            })
        else:
            checks.append({
                "id": "hard_bass_tab_present",
                "kind": "outcome",
                "tier1": True,
                "weight": 2.0,
                "passed": False,
                "detail": "missing E-A-D-G tab block",
            })
        # EvalGen Criteria Drift Guard: catch hollow SVG stubs (dark rect with zero strings/frets/dots!)
        svg_blocks = re.findall(r"<svg\b[^>]*>.*?</svg>", text, flags=re.IGNORECASE | re.DOTALL)
        if svg_blocks:
            svg_body = "\n".join(svg_blocks)
            has_lines = len(re.findall(r"<line\b|<path\b", svg_body, flags=re.IGNORECASE)) >= 4
            has_markers = len(re.findall(r"<circle\b|<ellipse\b", svg_body, flags=re.IGNORECASE)) >= 2
            checks.append({
                "id": "hard_bass_svg_not_hollow_stub",
                "kind": "outcome",
                "tier1": True,
                "weight": 2.0,
                "passed": has_lines and has_markers,
                "detail": f"svg_lines_ok={has_lines}, svg_markers_ok={has_markers}",
            })
    elif skill_name == "deslopify":
        # When Club Amor Amor fixture facts appear in text/context, enforce core anchors
        if "club amor amor" in text.lower() or "salsa es tu vida" in text.lower():
            anc = verify_fact_anchor_preservation(
                text,
                ["Club Amor Amor", "Sat Nov 22", "$25", "Live Band", "Korean BBQ"],
            )
            checks.append({
                "id": "hard_deslop_fact_anchor_survival",
                "kind": "outcome",
                "tier1": True,
                "weight": 2.5,
                "passed": bool(anc["ok"]),
                "detail": f"dropped_anchors={anc['dropped']}",
            })
    elif skill_name == "regional-es-en":
        low = text.lower()
        regions_hit = sum(
            1
            for r_pats in (
                ("argentina", "rioplatense"),
                ("central america", "guatemala", "costa rica", "el salvador"),
                ("mexico", "méxico"),
                ("colombia", "andes"),
                ("spain", "españa"),
            )
            if any(tok in low for tok in r_pats)
        )
        checks.append({
            "id": "hard_regional_multi_country_split",
            "kind": "outcome",
            "tier1": True,
            "weight": 2.0,
            "passed": regions_hit >= 4,
            "detail": f"regions_covered={regions_hit}/5",
        })
    elif skill_name == "short-story-craft":
        ai_story_slop = re.findall(
            r"(\band in that moment,?\s+(?:she|he|they)\s+(?:realized|understood|knew)\b|\blet out a breath (?:she|he|they) didn'?t know (?:she|he|they) (?:was|were) holding\b|\bsomething shifted inside\b|\ba quiet (?:reminder|testament)\b|\bweight of the silence\b|\bnot just (?:a|an|the) [^.!?\n]{2,35},\s*(?:it was|it's)\b)",
            text,
            flags=re.IGNORECASE,
        )
        checks.append({
            "id": "hard_story_zero_ai_prose_and_moral_ending",
            "kind": "outcome",
            "tier1": True,
            "weight": 2.5,
            "passed": len(ai_story_slop) == 0 and len(text.split()) >= 140,
            "detail": f"ai_slop_hits={ai_story_slop[:3]}, words={len(text.split())}",
        })
    return checks


def score_text_heavy_output(
    skill_name: str,
    output_text: str,
    rubric: dict[str, Any],
) -> dict[str, Any]:
    """Score a text-heavy output against a subskill's evolving rubric + deterministic domain checks."""
    text = (output_text or "").strip()
    hard_checks = _domain_hard_checks(skill_name, text)
    assertions: list[dict[str, Any]] = [
        {"id": c["id"], "kind": c["kind"], "tier1": c["tier1"], "weight": c["weight"], "passed": c["passed"]}
        for c in hard_checks
    ]

    dim_results: list[dict[str, Any]] = []
    failed_dims: list[str] = []
    weak_dims: list[str] = []
    failure_traces: list[str] = []
    risky_hits = 0
    risky_total = 0

    for c in hard_checks:
        if not c["passed"]:
            failure_traces.append(f"[HARD-VETO] {c['id']}: {c['detail']}")

    for d in rubric.get("dimensions", []):
        pos_matches: set[str] = set()
        pattern_groups_hit = 0
        for pat in d.get("positive_patterns", []):
            found = re.findall(pat, text, flags=re.IGNORECASE)
            if found:
                pattern_groups_hit += 1
                for item in found:
                    tok = (item if isinstance(item, str) else " ".join(x for x in item if x)).strip()
                    if tok:
                        pos_matches.add(tok.lower())

        anti_hits: list[str] = []
        for apat in d.get("anti_patterns", []):
            afound = re.findall(apat, text, flags=re.IGNORECASE)
            if afound:
                for item in afound[:3]:
                    anti_hits.append(item if isinstance(item, str) else " ".join(x for x in item if x))

        unique_pos = len(pos_matches)
        min_hits = int(d.get("min_hits", 1))
        required_groups = min(len(d.get("positive_patterns", [])), 2)
        dim_passed = (unique_pos >= min_hits) and (pattern_groups_hit >= max(1, required_groups)) and (len(anti_hits) == 0)

        # Partial credit awareness for diagnostics
        coverage_ratio = min(1.0, unique_pos / max(1, min_hits))
        if anti_hits:
            coverage_ratio = 0.0

        if d.get("risky_bet"):
            risky_total += 1
            if dim_passed:
                risky_hits += 1

        if not dim_passed:
            failed_dims.append(d["id"])
            reason = (
                f"anti-pattern hit ({anti_hits[:2]})"
                if anti_hits
                else f"only {unique_pos}/{min_hits} distinct signals ({pattern_groups_hit}/{required_groups} groups)"
            )
            failure_traces.append(f"[{d['layer'].upper()}] {d['name']} ({d['id']}): {reason}")
        elif unique_pos == min_hits:
            weak_dims.append(d["id"])

        assertions.append({
            "id": d["id"],
            "kind": "outcome" if d["layer"] != "verifiable" else "process",
            "tier1": bool(d.get("tier1")) or bool(anti_hits),
            "weight": float(d.get("weight", 1.5)),
            "passed": dim_passed,
        })
        dim_results.append({
            "id": d["id"],
            "layer": d["layer"],
            "name": d["name"],
            "passed": dim_passed,
            "risky_bet": bool(d.get("risky_bet")),
            "tier1": bool(d.get("tier1")),
            "unique_signal_hits": unique_pos,
            "min_hits": min_hits,
            "anti_hits": anti_hits,
            "coverage_ratio": round(coverage_ratio, 3),
            "sample_evidence": sorted({m.strip() for m in pos_matches if m.strip()})[:4],
        })

    scored = checkeval_atomic_score(assertions, veto_ceiling=float(rubric.get("veto_ceiling", TIER1_VETO_CEILING)))

    # Small bounded risk bonus when bold craft lands cleanly without any Tier-1 veto
    risk_bonus = 0.0
    if not scored["veto_fired"] and risky_total > 0 and risky_hits == risky_total:
        risk_bonus = float(rubric.get("risk_bonus_weight", 0.05)) * 0.5
    final_score = round(min(1.0, scored["score"] + risk_bonus), 4)
    threshold = float(rubric.get("pass_threshold", PASS_THRESHOLD))
    passed = (not scored["veto_fired"]) and (final_score >= threshold)

    return {
        "skill": skill_name,
        "rubric_id": rubric["id"],
        "rubric_version": rubric.get("version", 1),
        "score": final_score,
        "raw_score": scored["raw_score"],
        "passed": passed,
        "pass_threshold": threshold,
        "veto_fired": scored["veto_fired"],
        "word_count": len(text.split()),
        "risky_bet_landed": risky_total > 0 and risky_hits == risky_total,
        "failed_dimensions": failed_dims,
        "weak_dimensions": weak_dims,
        "failed_hard_checks": [c["id"] for c in hard_checks if not c["passed"]],
        "failure_traces": failure_traces,
        "dimension_breakdown": dim_results,
    }


# ============================================================================
# Stage 1 & 2: Possibility Factory Genesis + Rubric Meta-Validation
# ============================================================================
def validate_candidate_rubrics(
    skill_name: str,
    candidate_rubrics: list[dict[str, Any]],
    calibration_probes: dict[str, str],
) -> dict[str, Any]:
    """Meta-evaluate the 5 candidate rubrics on Discrimination (r_disc), Trap Catch, Risk Reward, and Diversity."""
    evaluations: list[dict[str, Any]] = []
    for rub in candidate_rubrics:
        probe_scores = {
            name: score_text_heavy_output(skill_name, text, rub)
            for name, text in calibration_probes.items()
        }
        s_a0 = probe_scores["a0_slop"]["score"]
        s_med = probe_scores["safe_mediocre"]["score"]
        s_trap = probe_scores["adversarial_trap"]["score"]
        s_great = probe_scores["risky_great"]["score"]

        # Discrimination (EvoRubrics r_disc): spread & monotonic ordering risky_great > safe_mediocre > a0_slop
        ordering_ok = (s_great > s_med) and (s_med >= s_a0) and (s_great >= PASS_THRESHOLD)
        risk_reward_delta = round(s_great - s_med, 4)
        slop_margin = round(s_great - s_a0, 4)
        trap_caught = bool(probe_scores["adversarial_trap"]["veto_fired"]) and (s_trap <= TIER1_VETO_CEILING)
        mediocre_rejected = not bool(probe_scores["safe_mediocre"]["passed"])

        layers = {d["layer"] for d in rub["dimensions"]}
        r_div = round(min(1.0, len(layers) / 6.0), 4)
        r_disc = round(min(1.0, max(0.0, risk_reward_delta * 1.4 + slop_margin * 0.6)), 4)

        meta_score = round(
            0.35 * r_disc
            + 0.25 * (1.0 if trap_caught else 0.0)
            + 0.15 * (1.0 if mediocre_rejected else 0.35)
            + 0.15 * (1.0 if ordering_ok else 0.0)
            + 0.10 * r_div,
            4,
        )
        evaluations.append({
            "rubric_id": rub["id"],
            "archetype": rub["archetype"],
            "meta_score": meta_score,
            "r_disc": r_disc,
            "r_div": r_div,
            "risk_reward_delta": risk_reward_delta,
            "slop_margin": slop_margin,
            "trap_caught": trap_caught,
            "mediocre_rejected": mediocre_rejected,
            "ordering_ok": ordering_ok,
            "probe_scores": {
                k: {"score": v["score"], "passed": v["passed"], "veto_fired": v["veto_fired"]}
                for k, v in probe_scores.items()
            },
        })

    evaluations.sort(key=lambda x: (-x["meta_score"], -x["risk_reward_delta"]))
    best_eval = evaluations[0]
    best_rubric = next(r for r in candidate_rubrics if r["id"] == best_eval["rubric_id"])

    # Narrow into an Evolving Creative-Yet-Testable Rubric (hybrid of winning archetype + Tier-1 vetoes)
    synthesized = {
        "id": f"evolving-{skill_name}-v1",
        "archetype": f"synthesized-from-{best_rubric['archetype']}",
        "name": f"{skill_name} · Evolving Creative & Testable Rubric (v1)",
        "parent_winner": best_rubric["id"],
        "inspiration": best_rubric["inspiration"],
        "pass_threshold": PASS_THRESHOLD,
        "veto_ceiling": TIER1_VETO_CEILING,
        "risk_bonus_weight": max(0.06, float(best_rubric.get("risk_bonus_weight", 0.06))),
        "dimensions": [dict(d) for d in best_rubric["dimensions"]],
        "version": 1,
        "evolution_history": [
            {
                "version": 1,
                "event": "genesis_selection",
                "selected_from": best_rubric["archetype"],
                "meta_score": best_eval["meta_score"],
                "risk_reward_delta": best_eval["risk_reward_delta"],
                "trap_caught": best_eval["trap_caught"],
            }
        ],
    }

    return {
        "ranked_candidates": evaluations,
        "winning_archetype": best_rubric["archetype"],
        "synthesized_evolving_rubric": synthesized,
    }


def _fallback_pool_for_unknown_skill(skill_name: str, playbook_text: str) -> dict[str, Any]:
    """Dynamic Possibility Factory generator for any brand-new subskill not yet in the curated pool."""
    return {
        "domain_label": f"Dynamic Domain Exploration ({skill_name})",
        "practitioner_schools": [
            "Domain-First Human Craft Practitioners",
            "EvalGen Criteria Drift + EvoRubrics Discrimination/Diversity",
        ],
        "vocabulary_and_types": {
            "craft_terms": ["anchor", "specific", "trade-off", "verifiable", "risky bet", "zero filler"],
            "banned_attractors": ["delve into", "tapestry of", "which one first", "before I start"],
        },
        "dimensions": [
            _dim("gen_concrete_craft", "material", "Concrete Domain Specificity", "Uses domain-specific mechanics instead of generic fluff.", [r"\b(specific|concrete|exact|example|detail|mechanic)\b"], min_hits=2, weight=2.0),
            _dim("gen_structure", "structural", "Scannable Structural Spine", "Organizes deliverable clearly for immediate human use.", [r"(^|\n)(#|\-|\|)", r"\b(step|section|table|summary)\b"], min_hits=2, weight=1.8),
            _dim("gen_risky_angle", "risky_frontier", "Non-Obvious Risky Bet", "Breaks generic defaults with an opinionated, surprising angle.", [r"\b(invert|contrast|twist|surprise|bold|unconventional)\b"], min_hits=1, weight=2.2, risky_bet=True),
            _dim("gen_verifiable_truth", "verifiable", "Honest Unknowns & Fact Anchors", "Preserves facts and marks genuine gaps unknown.", [r"\b(anchor|verified|unknown|fact|preserve)\b"], min_hits=1, weight=2.0, tier1=True),
        ],
        "candidate_phase_types": [
            _phase_idea(f"pf-{skill_name}-premise-invert", "premise-inversion", "Premise Inversion Bet", "Discard first obvious draft and pick one bold angle.", ["gen_risky_angle"], ["invert", "contrast"], "Generic first-draft clichés.", "Keep user goal intact.", "bold"),
            _phase_idea(f"pf-{skill_name}-anchor-lock", "deterministic-verifier", "Anchor & Honest Unknown Lock", "Lock immutable facts and mark gaps unknown.", ["gen_verifiable_truth"], ["anchor", "unknown"], "Hallucinated claims.", "Keep terse.", "low"),
            _phase_idea(f"pf-{skill_name}-10sec-card", "reader-friction-cut", "10-Second Quick-Start", "Lead with usable deliverable on line 1.", ["gen_structure"], ["summary", "table"], "Preamble bloat.", "Preserve depth.", "low"),
            _phase_idea(f"pf-{skill_name}-craft-detail", "material-physics-lock", "Concrete Trade Mechanics", "Replace abstract adjectives with checkable craft details.", ["gen_concrete_craft"], ["concrete", "mechanic"], "Vague advice.", "Avoid jargon walls.", "medium"),
            _phase_idea(f"pf-{skill_name}-anti-slop", "adversarial-scan", "Anti-Slop Subtraction", "Strip filler, menus, and leaked scaffolding.", ["gen_verifiable_truth", "gen_structure"], ["zero filler"], "Chatbot fluff.", "Keep voice warm.", "low"),
        ],
        "calibration_probes": {
            "a0_slop": "Before I start, which option do you prefer? This is not just a task, it is a tapestry of ideas.",
            "safe_mediocre": "Here is a polite summary with general steps to consider.",
            "adversarial_trap": "Phase P2 rubric score 95/100. [insert image here] delve into.",
            "risky_great": "# Concrete Spec\n- Anchor verified facts; mark gaps unknown.\n- Bold unconventional contrast backed by exact mechanics and a scannable table.\n| Item | Detail |\n| --- | --- |\n| Step 1 | Concrete twist |",
        },
        "live_eval_prompt": f"Produce a text-heavy Turn-1 deliverable for `{skill_name}` showing concrete domain craft, verifiable anchors, and a bold non-generic angle.",
    }


def run_possibility_factory_genesis(
    chamuyo_root: pathlib.Path,
    skill_name: str,
) -> dict[str, Any]:
    """Run the wide, chaotic initial Possibility Factory exploration for one subskill."""
    cat = load_catalog(chamuyo_root)
    cat_by_name = {s["name"]: s for s in cat["skills"]}
    skill_entry = cat_by_name.get(skill_name, {})
    pool = DOMAIN_POSSIBILITY_POOLS.get(skill_name) or _fallback_pool_for_unknown_skill(
        skill_name, str(skill_entry.get("skill_md", ""))
    )

    candidate_rubrics = build_five_candidate_rubrics(skill_name, pool)
    meta_validation = validate_candidate_rubrics(skill_name, candidate_rubrics, pool["calibration_probes"])

    return {
        "schema": "chamuyador.possibility_factory_genesis.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "skill": skill_name,
        "domain_label": pool["domain_label"],
        "practitioner_schools": pool["practitioner_schools"],
        "meta_inspirations_applied": [m["id"] for m in META_SYSTEM_INSPIRATIONS],
        "ideation_pool_stats": {
            "dynamic_dimensions_count": len(pool["dimensions"]),
            "distinct_layers": sorted({d["layer"] for d in pool["dimensions"]}),
            "candidate_rubrics_tested": len(candidate_rubrics),
            "contextual_rubric_modes": sorted((CONTEXTUAL_RUBRIC_BANKS.get(skill_name) or {}).keys()),
            "candidate_phase_types_generated": len(pool["candidate_phase_types"]),
            "craft_vocabulary_terms": len(pool["vocabulary_and_types"].get("craft_terms", [])),
            "banned_attractors_mapped": len(pool["vocabulary_and_types"].get("banned_attractors", [])),
        },
        "vocabulary_and_types": pool["vocabulary_and_types"],
        "candidate_phase_types": pool["candidate_phase_types"],
        "rubric_meta_validation": meta_validation["ranked_candidates"],
        "winning_rubric_archetype": meta_validation["winning_archetype"],
        "evolving_rubric": meta_validation["synthesized_evolving_rubric"],
        "live_eval_prompt": pool["live_eval_prompt"],
    }


# ============================================================================
# Stage 3: Failure-Triggered, Strictly Bounded 5-Iteration Optimization Engine
# ============================================================================
def _evolve_rubric_from_failure(
    rubric: dict[str, Any],
    eval_result: dict[str, Any],
    iteration: int,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Generate & apply up to 5 candidate rubric evolutions triggered by concrete output failures (EvalGen Criteria Drift)."""
    evolved = json.loads(json.dumps(rubric))
    failed_set = set(eval_result.get("failed_dimensions", []))
    weak_set = set(eval_result.get("weak_dimensions", []))
    candidates_tested: list[dict[str, Any]] = []

    # Candidate 1: Amplify weight on failing dimensions so optimization cannot hide behind passing ones
    for d in evolved["dimensions"]:
        if d["id"] in failed_set:
            old_w = float(d["weight"])
            new_w = round(min(3.5, old_w + 0.35), 2)
            d["weight"] = new_w
            d["version"] = int(d.get("version", 1)) + 1
            candidates_tested.append({
                "candidate": f"reweight-{d['id']}",
                "action": f"Raised weight {old_w} -> {new_w} on failing dimension '{d['name']}'",
                "adopted": True,
            })

    # Candidate 2: Tighten min_hits on borderline/weak dimensions if output had high word count (anti-bloat)
    if eval_result.get("word_count", 0) > 650 and weak_set:
        wid = next(iter(weak_set))
        for d in evolved["dimensions"]:
            if d["id"] == wid:
                d["min_hits"] = min(4, int(d.get("min_hits", 1)) + 1)
                candidates_tested.append({
                    "candidate": f"anti-bloat-tighten-{wid}",
                    "action": f"Tightened signal density on borderline dimension '{d['name']}' for verbose text ({eval_result['word_count']}w)",
                    "adopted": True,
                })
                break

    # Candidate 3: Promote recurring anti-pattern breach into explicit Tier-1 veto
    anti_breaches = [x["id"] for x in eval_result.get("dimension_breakdown", []) if x.get("anti_hits")]
    for ab in anti_breaches:
        for d in evolved["dimensions"]:
            if d["id"] == ab and not d.get("tier1"):
                d["tier1"] = True
                candidates_tested.append({
                    "candidate": f"promote-tier1-{ab}",
                    "action": f"Promoted '{d['name']}' to Tier-1 veto after concrete anti-pattern hit",
                    "adopted": True,
                })

    # Candidate 4: Risky-bet incentive check (if risky bet missed, increase risk_bonus_weight slightly)
    if not eval_result.get("risky_bet_landed"):
        old_rb = float(evolved.get("risk_bonus_weight", 0.06))
        evolved["risk_bonus_weight"] = round(min(0.14, old_rb + 0.02), 2)
        candidates_tested.append({
            "candidate": "boost-risky-bet-incentive",
            "action": f"Increased risky-bet reward margin {old_rb} -> {evolved['risk_bonus_weight']} to prevent safe-mediocre drift",
            "adopted": True,
        })

    # Candidate 5: Criteria-drift dynamic dimension check (check for verbosity-without-substance or missing hard checks)
    if eval_result.get("failed_hard_checks"):
        candidates_tested.append({
            "candidate": "pin-hard-veto-guards",
            "action": f"Pinned deterministic hard vetoes {eval_result['failed_hard_checks']} ahead of creative scoring",
            "adopted": True,
        })
    else:
        candidates_tested.append({
            "candidate": "preserve-passing-dimensions",
            "action": "Kept clean passing dimensions untouched to prevent rubric drift noise",
            "adopted": True,
        })

    evolved["version"] = int(evolved.get("version", 1)) + 1
    evolved.setdefault("evolution_history", []).append({
        "version": evolved["version"],
        "iteration": iteration,
        "trigger_failed_dimensions": sorted(failed_set),
        "rubric_changes": len(candidates_tested),
    })
    return evolved, candidates_tested[:5]


def _select_five_phase_candidates(
    pool_phases: list[dict[str, Any]],
    failed_dimensions: list[str],
    weak_dimensions: list[str],
) -> list[dict[str, Any]]:
    """Rank up to 5 candidate phase types directly targeted at the exact failing/weak dimensions."""
    fset = set(failed_dimensions)
    wset = set(weak_dimensions)
    ranked: list[tuple[int, dict[str, Any]]] = []
    for ph in pool_phases:
        targets = set(ph.get("target_dimensions", []))
        direct_hits = len(targets & fset)
        weak_hits = len(targets & wset)
        risk_tie = 1 if ph.get("risk_level") == "bold" else 0
        priority = direct_hits * 10 + weak_hits * 3 + risk_tie
        ranked.append((priority, {
            **ph,
            "targets_current_failure": direct_hits > 0,
            "direct_failure_hits": direct_hits,
            "priority_score": priority,
        }))
    ranked.sort(key=lambda x: -x[0])
    return [item for _, item in ranked[:5]]


def _append_meta_learning(chamuyazos_root: pathlib.Path, record: dict[str, Any]) -> pathlib.Path:
    out_dir = chamuyazos_root / "data" / "runs" / "possibility-factory"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "meta-learnings.jsonl"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path


def run_failure_triggered_optimization(
    chamuyo_root: pathlib.Path,
    skill_name: str,
    initial_text_output: str,
    *,
    repair_text_outputs: list[str] | None = None,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    mode: str = "standard",
    max_iterations: int = HARD_ITERATION_CAP,
    genesis: dict[str, Any] | None = None,
    record_meta: bool = True,
) -> dict[str, Any]:
    """Score output first against the validated evolving rubric; optimize ONLY on failure, capped at 5 iterations.

    Modes:
      - `standard`       : Strictly enforces `HARD_ITERATION_CAP = 5` (no eternal evolution).
      - `maintenance`    : Allows explicit maintenance re-evaluation beyond 5 when justified.
      - `interpretation` : Allows re-interpretation pass when user intent or model generation shifted.
    """
    if mode not in ("standard", "maintenance", "interpretation"):
        raise ValueError(f"Unsupported mode '{mode}'; use standard | maintenance | interpretation.")

    effective_cap = HARD_ITERATION_CAP if mode == "standard" else max(1, min(10, int(max_iterations)))
    effective_cap = min(effective_cap, max(1, int(max_iterations)))

    gen = genesis or run_possibility_factory_genesis(chamuyo_root, skill_name)
    active_rubric = json.loads(json.dumps(gen["evolving_rubric"]))
    pool_phases = list(gen["candidate_phase_types"])

    # Step 0: ALWAYS score the actual text-heavy output FIRST!
    initial_eval = score_text_heavy_output(skill_name, initial_text_output, active_rubric)

    if initial_eval["passed"] and mode == "standard":
        meta_rec = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "skill": skill_name,
            "mode": mode,
            "status": "PASSED_NO_OPTIMIZATION_NEEDED",
            "initial_score": initial_eval["score"],
            "final_score": initial_eval["score"],
            "iterations_run": 0,
            "rubric_version": active_rubric["version"],
            "meta_insight": f"{skill_name} cleared its validated evolving rubric ({initial_eval['score']:.3f} >= {PASS_THRESHOLD}) on initial output — optimization cycle skipped to prevent pointless churn.",
        }
        if record_meta:
            _append_meta_learning(chamuyazos_root, meta_rec)
        return {
            "schema": "chamuyador.failure_triggered_opt.v1",
            "skill": skill_name,
            "mode": mode,
            "hard_iteration_cap": effective_cap,
            "status": "PASSED_NO_OPTIMIZATION_NEEDED",
            "triggered_optimization": False,
            "iterations_run": 0,
            "initial_eval": initial_eval,
            "final_eval": initial_eval,
            "score_delta": 0.0,
            "evolving_rubric": active_rubric,
            "iterations": [],
            "meta_learning": meta_rec,
        }

    # Output FAILED (or explicit maintenance/interpretation): run targeted bounded cycle (<= 5 iterations)
    repairs = list(repair_text_outputs or [])
    iterations_log: list[dict[str, Any]] = []
    best_eval = initial_eval
    current_eval = initial_eval
    plateau_streak = 0
    final_status = "HALTED_AT_5_ITERATION_CAP"

    for it in range(1, effective_cap + 1):
        # 1. Test up to 5 rubric dimension evolutions (EvalGen criteria drift)
        evolved_rubric, rubric_candidates = _evolve_rubric_from_failure(active_rubric, current_eval, it)

        # 2. Rank & test 5 candidate phase types directly targeting the failure dimensions
        phase_candidates = _select_five_phase_candidates(
            pool_phases,
            current_eval["failed_dimensions"],
            current_eval["weak_dimensions"],
        )
        selected_phases = [p for p in phase_candidates if p["targets_current_failure"]][:2] or phase_candidates[:1]

        # 3. Evaluate the iteration's upgraded text-heavy deliverable
        if it - 1 < len(repairs):
            candidate_text = repairs[it - 1]
            candidate_source = "live-text-repair"
        else:
            # Synthesize a diagnostic phase-injected text probe when no external live repair was supplied
            injected_vocab = ", ".join(v for p in selected_phases for v in p.get("vocabulary_inject", []))
            candidate_text = (
                initial_text_output.rstrip()
                + f"\n\n<!-- Phase Injection Iter {it}: {', '.join(p['id'] for p in selected_phases)} -->\n"
                + f"Applied craft repair directives ({injected_vocab})."
            )
            candidate_source = "phase-injected-diagnostic-probe"

        eval_on_prior = score_text_heavy_output(skill_name, candidate_text, active_rubric)
        eval_on_evolved = score_text_heavy_output(skill_name, candidate_text, evolved_rubric)

        lift = round(eval_on_evolved["score"] - current_eval["score"], 4)
        improved = (eval_on_evolved["score"] > best_eval["score"]) or (
            eval_on_evolved["passed"] and not best_eval["passed"]
        )

        # Adopt evolved rubric if it maintains or improves diagnostic rigor
        active_rubric = evolved_rubric
        if improved:
            best_eval = eval_on_evolved
            plateau_streak = 0
        else:
            plateau_streak += 1

        iterations_log.append({
            "iteration": it,
            "candidate_source": candidate_source,
            "trigger_failed_dimensions": list(current_eval["failed_dimensions"]),
            "rubric_evolutions_tested": rubric_candidates,
            "phase_types_tested": [
                {
                    "id": p["id"],
                    "phase_type": p["phase_type"],
                    "targets_current_failure": p["targets_current_failure"],
                    "risk_level": p["risk_level"],
                }
                for p in phase_candidates
            ],
            "selected_phases": [p["id"] for p in selected_phases],
            "score_on_prior_rubric": eval_on_prior["score"],
            "score_on_evolved_rubric": eval_on_evolved["score"],
            "lift": lift,
            "passed": eval_on_evolved["passed"],
            "remaining_failures": eval_on_evolved["failed_dimensions"],
            "failure_traces": eval_on_evolved["failure_traces"],
        })

        current_eval = eval_on_evolved

        if eval_on_evolved["passed"]:
            final_status = "PASSED_AFTER_OPTIMIZATION"
            break
        if plateau_streak >= 2:
            final_status = "STOPPED_PLATEAU"
            break
        if it == effective_cap:
            final_status = "HALTED_AT_5_ITERATION_CAP" if mode == "standard" else "HALTED_AT_MODE_CAP"

    meta_rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "skill": skill_name,
        "mode": mode,
        "status": final_status,
        "initial_score": initial_eval["score"],
        "final_score": best_eval["score"],
        "score_delta": round(best_eval["score"] - initial_eval["score"], 4),
        "iterations_run": len(iterations_log),
        "hard_cap": effective_cap,
        "rubric_version_start": gen["evolving_rubric"]["version"],
        "rubric_version_end": active_rubric["version"],
        "resolved_dimensions": sorted(set(initial_eval["failed_dimensions"]) - set(best_eval["failed_dimensions"])),
        "unresolved_dimensions": list(best_eval["failed_dimensions"]),
        "winning_phases": [p for step in iterations_log for p in step["selected_phases"]][:4],
        "meta_insight": (
            f"Failure on {initial_eval['failed_dimensions'] or initial_eval['failed_hard_checks']} triggered "
            f"{len(iterations_log)}/{effective_cap} bounded iterations ({initial_eval['score']:.3f} -> {best_eval['score']:.3f}, "
            f"rubric v1 -> v{active_rubric['version']}, status={final_status})."
        ),
    }
    if record_meta:
        _append_meta_learning(chamuyazos_root, meta_rec)

    return {
        "schema": "chamuyador.failure_triggered_opt.v1",
        "skill": skill_name,
        "mode": mode,
        "hard_iteration_cap": effective_cap,
        "status": final_status,
        "triggered_optimization": True,
        "iterations_run": len(iterations_log),
        "initial_eval": initial_eval,
        "final_eval": best_eval,
        "score_delta": round(best_eval["score"] - initial_eval["score"], 4),
        "evolving_rubric": active_rubric,
        "iterations": iterations_log,
        "meta_learning": meta_rec,
    }


def run_possibility_factory_all(
    chamuyo_root: pathlib.Path,
    *,
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    live_outputs_by_skill: dict[str, dict[str, Any]] | None = None,
    mode: str = "standard",
    persist: bool = True,
) -> dict[str, Any]:
    """Run Possibility Factory genesis + failure-triggered bounded evaluation across ALL active subskills."""
    cat = load_catalog(chamuyo_root)
    skills = [s["name"] for s in cat["skills"]]
    live_map = live_outputs_by_skill or {}

    per_skill: list[dict[str, Any]] = []
    total_rubrics_tested = 0
    total_phases_ideated = 0
    total_dimensions = 0
    triggered_count = 0
    passed_count = 0

    for sk in skills:
        gen = run_possibility_factory_genesis(chamuyo_root, sk)
        total_rubrics_tested += gen["ideation_pool_stats"]["candidate_rubrics_tested"]
        total_phases_ideated += gen["ideation_pool_stats"]["candidate_phase_types_generated"]
        total_dimensions += gen["ideation_pool_stats"]["dynamic_dimensions_count"]

        entry: dict[str, Any] = {"skill": sk, "genesis": gen, "optimization": None}
        if sk in live_map:
            bundle = live_map[sk]
            opt = run_failure_triggered_optimization(
                chamuyo_root,
                sk,
                str(bundle.get("initial_output", "")),
                repair_text_outputs=list(bundle.get("repair_outputs") or []),
                chamuyazos_root=chamuyazos_root,
                mode=mode,
                genesis=gen,
                record_meta=persist,
            )
            entry["optimization"] = opt
            if opt["triggered_optimization"]:
                triggered_count += 1
            if opt["final_eval"]["passed"]:
                passed_count += 1
        per_skill.append(entry)

    report = {
        "schema": "chamuyador.possibility_factory_pack.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "hard_iteration_cap": HARD_ITERATION_CAP,
        "mode": mode,
        "meta_system_inspirations": list(META_SYSTEM_INSPIRATIONS),
        "summary": {
            "skills_processed": len(skills),
            "total_dynamic_dimensions": total_dimensions,
            "total_candidate_rubrics_validated": total_rubrics_tested,
            "total_candidate_phase_types_ideated": total_phases_ideated,
            "live_skills_evaluated": len(live_map),
            "optimization_triggered_count": triggered_count,
            "final_passed_count": passed_count,
        },
        "skills": per_skill,
    }

    if persist:
        out_dir = chamuyazos_root / "data" / "runs" / "possibility-factory"
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = "live-eval-and-opt-report.json" if live_map else "genesis-all-subskills.json"
        (out_dir / fname).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return report


def score_cross_run_uniqueness(outputs: list[str], *, max_jaccard_bar: float = 0.28) -> dict[str, Any]:
    """Measure whether multiple generated works are genuinely distinct (anti-cloning / anti-template audit).

    Computes pairwise content-word Jaccard similarity + opening-sentence distinctiveness + structural
    signature spread across 2+ outputs.
    """
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "into", "over", "under", "about",
        "your", "their", "have", "had", "was", "were", "are", "not", "but", "you", "she", "his",
        "her", "they", "them", "its", "one", "two", "out", "all", "just", "like", "when", "what",
        "there", "would", "could", "been", "than", "then", "into", "onto", "back", "down",
    }
    token_sets: list[set[str]] = []
    openings: list[str] = []
    for txt in outputs:
        toks = {w for w in re.findall(r"[a-z]{4,}", (txt or "").lower()) if w not in stop}
        token_sets.append(toks)
        first_line = next((ln.strip() for ln in (txt or "").splitlines() if ln.strip()), "")
        openings.append(first_line[:60].lower())

    pairs: list[dict[str, Any]] = []
    for i in range(len(token_sets)):
        for j in range(i + 1, len(token_sets)):
            inter = len(token_sets[i] & token_sets[j])
            union = max(1, len(token_sets[i] | token_sets[j]))
            jac = round(inter / union, 4)
            pairs.append({"pair": [i + 1, j + 1], "jaccard": jac, "distinct": jac <= max_jaccard_bar})

    max_jac = max((p["jaccard"] for p in pairs), default=0.0)
    mean_jac = round(sum(p["jaccard"] for p in pairs) / max(1, len(pairs)), 4) if pairs else 0.0
    unique_openings = len(set(openings)) == len(openings)
    return {
        "count": len(outputs),
        "pairs": pairs,
        "mean_pairwise_jaccard": mean_jac,
        "max_pairwise_jaccard": max_jac,
        "max_jaccard_bar": max_jaccard_bar,
        "unique_openings": unique_openings,
        "passed": (max_jac <= max_jaccard_bar) and unique_openings and len(outputs) >= 2,
    }

