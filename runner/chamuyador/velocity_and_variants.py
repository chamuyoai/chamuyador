"""Velocity Lanes, Auto-Shared Phase Discovery, Environment Variants, Creative Drives & Live Strands Scanner.

Fast-tracks text, code, routing, UI, game, and rich IMAGE skills (`max_workers=8`, cheap-first Cascade gates)
while reserving the heavy render barrier strictly for full VIDEO and SONG production.
"""
from __future__ import annotations

import pathlib
from collections import defaultdict
from typing import Any

from .checks import parse_frontmatter, resolve_subskills_dir, subskill_playbook_path

# Only full video and song rendering sit behind the heavy-media barrier.
# Images (comic-pages, deslopify, posters) fly in the fast-aggressive lane!
MEDIA_BARRIER_SKILLS = {"bass-practice"}

CREATIVE_AXES = {
    "era_geography": [
        "1978 Rosario riverport winter",
        "1994 Osaka arcade back-alley dusk",
        "1966 Lisbon hillside tram morning",
        "2009 Córdoba dry sierra market noon",
        "1958 Havana courtyard rain break",
        "1987 Oaxaca printshop midnight",
    ],
    "structural_engine": [
        "silent slice-of-life friction",
        "three-beat folk fable with inverted punchline",
        "misdirection heist told through objects",
        "observational documentary miniature",
        "quiet bottle duel before a storm",
        "call-and-response rhythm piece",
    ],
    "tactile_medium": [
        "two-color risograph with slight misregistration",
        "wet gouache on rough cold-press rag paper",
        "hand-inked dip pen + coarse Ben-Day screentone",
        "overcast 16mm Kodak Tri-X grain",
        "cut-paper collage with torn newsprint edges",
        "woodblock ink impression on warm kozo",
    ],
    "sonic_texture": [
        "dry upright bass + brushed snare room tone",
        "detuned cassette tape hiss + solo nylon guitar",
        "distant harbor horn + off-grid handclaps",
        "woodblock clicks + bowed cello harmonics",
        "street-vendor murmur + muted trumpet motif",
        "rain on corrugated tin + analog Rhodes chord",
    ],
    "emotional_temperature": [
        "dry deadpan warmth",
        "quiet stubborn pride",
        "impatient tenderness",
        "sun-bleached nostalgia without tears",
        "mischievous calm",
        "brisk everyday wonder",
    ],
    "anti_ai_taboo": [
        "no neon cyan/magenta rain reflections",
        "no symmetrical centered hero pose with glowing rim light",
        "no glossy plastic skin highlights or bokeh sparkle dust",
        "no sweeping drone-shot slow-motion cliché",
        "no melodramatic monologue or 'in a world where' opening",
        "no floating sticker hearts/flares or clipart bursts",
    ],
}

ADOPTED_STRANDS_FEATURES = {
    "Agent",
    "BedrockModel",
    "AgentSkills",
    "Experiment",
    "Optimizer",
    "Proposer",
    "Alternate",
    "TPE",
    "Thompson",
    "Pareto",
    "WeightedSum",
    "BayesBenchModel",
    "FileText",
    "JsonField",
    "SkillLibrary",
    "Reflection",
    "Split",
    "Budget",
    "FinalPick",
    "AtMost",
    "Cascade",
    "TypedRubricEvaluator",
    "GraphBuilder",
    "SnapshotSessionManager",
}

HIGH_LEVERAGE_OPPORTUNITIES = (
    ("SkillSelectionAccuracyEvaluator", "evaluators", "Opt-in Ergo router accuracy scorer (factory wired in strands_cascade.py; awaits Bedrock allowlist)."),
    ("SkillInstructionFollowingEvaluator", "evaluators", "Opt-in Ergo PLAYBOOK compliance scorer (factory wired in strands_cascade.py; awaits Bedrock allowlist)."),
    ("MultimodalOverallQualityEvaluator", "evaluators", "Direct image quality grading for fast-lane visual skills (deslopify, comic-pages)."),
    ("StereotypingEvaluator", "evaluators", "Guards cultural authenticity and catches lazy AI tropes in story/poster/translation skills."),
    ("TrajectoryEvaluator", "evaluators", "Grades multi-step tool/phase execution trajectories across 2-turn steering conversations."),
    ("InteractionsEvaluator", "evaluators", "Scores multi-turn user-assistant friction and Turn-2 steer precision."),
    ("ToolDescriptions", "optimization", "Lets Optimizer tune the 7 internal agents' @tool descriptions alongside numeric knobs."),
    ("DynamicSkillLibrary", "optimization", "Allows Strands to evolve which subskills exist, merge, or split across generations."),
    ("ExperimentGenerator", "generators", "Auto-generates balanced eval cases to lift sparse subskills (bass-practice, regional-es-en, comic-pages) up to n>=20 power."),
    ("Swarm", "multiagent", "Autonomous handoff collaboration across Inspector/Challenger/Judge/Steward agents beyond fixed DAG edges."),
    ("ActorSimulator", "simulation", "Simulates real Turn-1 -> Turn-2 user steering conversations to stress-test conversational skills."),
)


def classify_velocity_lane(skill_name: str) -> dict[str, Any]:
    if skill_name in MEDIA_BARRIER_SKILLS:
        return {
            "lane": "media-barrier",
            "reason": "Full video/song renders carry render cost; prompt & beat structure still iterate fast.",
            "variant": "heavy-video-song",
            "fast_promote": False,
        }
    is_image = skill_name in {"comic-pages", "deslopify"}
    return {
        "lane": "fast-aggressive",
        "reason": "Rich image skills stay fast alongside text/code/UI — zero heavy video/song render barrier." if is_image else "Text/code/craft skill — parallel fast-lane optimization with immediate non-regression promotion.",
        "variant": "fast-image" if is_image else "default",
        "fast_promote": True,
    }


def list_phase_variants(chamuyo_root: pathlib.Path) -> list[dict[str, Any]]:
    vdir = chamuyo_root / "shared" / "phases" / "variants"
    if not vdir.exists():
        return []
    out: list[dict[str, Any]] = []
    for p in sorted(vdir.glob("*.md")):
        meta, body = parse_frontmatter(p.read_text(encoding="utf-8"))
        out.append({
            "file": p.name,
            "base_phase": str(meta.get("id", p.stem.split(".")[0])),
            "variant": str(meta.get("variant", "default")),
            "env": str(meta.get("env", "general")),
            "prevents": str(meta.get("prevents", "")),
            "words": len(body.split()),
        })
    return out


def resolve_phase_variant(chamuyo_root: pathlib.Path, base_phase: str, env_tag: str) -> str | None:
    for v in list_phase_variants(chamuyo_root):
        if v["base_phase"] == base_phase and (v["env"] == env_tag or v["variant"] == env_tag):
            return v["file"]
    return None


def discover_shared_phase_candidates(chamuyo_root: pathlib.Path) -> list[dict[str, Any]]:
    usage: dict[str, list[str]] = defaultdict(list)
    for d in sorted(p for p in resolve_subskills_dir(chamuyo_root).iterdir() if p.is_dir()):
        ef = subskill_playbook_path(d)
        if ef.exists():
            meta, _ = parse_frontmatter(ef.read_text(encoding="utf-8"))
            sname = d.name
            for pid in meta.get("phases", []):
                usage[str(pid)].append(sname)
    return [
        {"phase_id": pid, "used_by": sorted(skills), "reuse_count": len(skills)}
        for pid, skills in sorted(usage.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        if len(skills) >= 2
    ]


def generate_media_creative_drive(generation: int = 0) -> dict[str, str]:
    """Rotate every axis cleanly so consecutive media generations never recycle AI defaults."""
    drive: dict[str, str] = {"generation": f"gen-{generation}"}
    keys = list(CREATIVE_AXES.keys())
    # Use strides coprime to 6 so every axis cycles through all 6 distinct options before repeating!
    strides = (1, 5, 1, 5, 1, 5)
    for i, axis in enumerate(keys):
        opts = CREATIVE_AXES[axis]
        idx = (generation * strides[i % len(strides)] + i) % len(opts)
        drive[axis] = opts[idx]
    return drive


def inspect_strands_opportunities() -> dict[str, Any]:
    """Inspect the actually-installed AWS Strands SDK packages dynamically."""
    import strands.multiagent as ma
    import strands.session as se
    import strands_evals.evaluators as ev
    import strands_evals.generators as gen
    import strands_evals.optimization as opt
    import strands_evals.simulation as sim

    available_map = {
        "evaluators": set(dir(ev)),
        "optimization": set(dir(opt)),
        "generators": set(dir(gen)),
        "multiagent": set(dir(ma)),
        "session": set(dir(se)),
        "simulation": set(dir(sim)),
    }
    missed = []
    for sym, mod, why in HIGH_LEVERAGE_OPPORTUNITIES:
        if sym in available_map.get(mod, set()):
            missed.append({"symbol": sym, "module": f"strands.{mod}" if mod in ("multiagent", "session") else f"strands_evals.{mod}", "impact": why, "status": "installed-not-yet-wired"})
    return {
        "adopted_count": len(ADOPTED_STRANDS_FEATURES),
        "adopted": sorted(ADOPTED_STRANDS_FEATURES),
        "missed_count": len(missed),
        "opportunities": missed,
        "parallel_fast_lane_workers": 8,
    }


def build_velocity_report(chamuyo_root: pathlib.Path) -> dict[str, Any]:
    skills = sorted(d.name for d in resolve_subskills_dir(chamuyo_root).iterdir() if d.is_dir())
    lanes = [{"skill": s, **classify_velocity_lane(s)} for s in skills]
    fast_count = sum(1 for x in lanes if x["lane"] == "fast-aggressive")
    barrier_count = sum(1 for x in lanes if x["lane"] == "media-barrier")
    return {
        "schema": "chamuyador.velocity_and_variants.v1",
        "fast_lane_count": fast_count,
        "media_barrier_count": barrier_count,
        "lanes": lanes,
        "phase_variants": list_phase_variants(chamuyo_root),
        "shared_phases": discover_shared_phase_candidates(chamuyo_root),
        "creative_drives": [generate_media_creative_drive(g) for g in range(4)],
        "strands_opportunities": inspect_strands_opportunities(),
    }
