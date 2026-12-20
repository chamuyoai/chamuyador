"""Past-Run User Taste Profile Miner ("20 Wuxia Future Stories" Preference Engine).

Mines past interaction traces (`chamuyazos/data/flow/*.jsonl`, `chamuyazos/data/memory/*.jsonl`,
user opinions, and run logs) to surface recurring user taste clusters & aesthetic affinities.

When a user repeatedly explores a domain/style intersection (e.g., 20 wuxia-future stories,
dark moody salsa nightlife flyers, cumbia-funk ghost-note basslines, or Rioplatense produce Spanish),
Chamuyador proactively proposes targeted taste elevations:
  - Bespoke domain craft vocabulary, staging rhythms, and banned subgenre clichés
  - Reference pack / Taste Preset enrichment or dedicated subskill proposal
  - Zero Turn-1 chat interruptions — proposals surface inside the Chamuyador workbench & optional memory.
"""
from __future__ import annotations

import json
import pathlib
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

DEFAULT_CHAMUYAZOS = pathlib.Path(__file__).resolve().parents[3] / "chamuyazos"

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "over", "under", "about",
    "your", "their", "have", "make", "give", "want", "need", "like", "just", "more", "less",
    "very", "good", "best", "real", "turn", "skill", "prompt", "page", "pages", "run", "runs",
    "zero", "keep", "never", "always", "all", "one", "two", "using", "based", "check", "test",
    "local", "chamuyo", "subskill", "phase", "phases", "note", "notes", "feedback", "signal",
}

# Curated high-craft domain archetypes + dynamic discovery for any emergent cluster
KNOWN_TASTE_CLUSTERS: list[dict[str, Any]] = [
    {
        "id": "wuxia-futurism",
        "label": "Wuxia Futurism & Cyber-Martial Worlds",
        "keywords": ["wuxia", "jianghu", "xianxia", "martial", "swordsman", "kung fu", "cultivation", "futuristic", "cyberpunk", "neon", "orbital", "sci-fi", "future"],
        "requires_any_anchor": ["wuxia", "jianghu", "xianxia", "martial", "cultivation"],
        "elevation_moves": [
            "Pair kinetic ink-brush choreography (`#150`/`#89` calligraphic motion smears) with lived-in industrial futurism instead of generic neon-katana tropes.",
            "Ban hollow 'chosen-one qi glow' clichés; ground martial physics in weight, breath cadence, faction debt, and futuristic tool wear.",
            "Build a reusable `wuxia-future` reference deck (sect etiquette, architectural contrasts, duel pacing beats, tragic-ironic vs earned-truce endings).",
        ],
        "recommended_action": "Create a dedicated `wuxia-future` taste preset (and reference sheet) shared by `story-sparks` and `comic-pages`.",
    },
    {
        "id": "tactile-indie-comics",
        "label": "Tactile Experimental Comics & Visual Storytelling",
        "keywords": ["comic", "manga", "panel", "marquetry", "risograph", "sign-painter", "taipei", "rooftop", "art is story", "gutter", "ink", "woodcut", "story"],
        "requires_any_anchor": ["comic", "panel", "marquetry", "risograph", "gutter", "taipei"],
        "elevation_moves": [
            "Keep expanding Sector VII–XII physical craft mediums (wood veneer, enamel, stencil, linocut) where figure & ground obey identical material physics.",
            "Lock 1–2 poster-calm establishing frames so architectural panel ruptures carry real emotional shock.",
            "Feed `story-sparks` spliced Style + Environment + Resolution vectors directly into `comic-pages` Turn-1 issue generation.",
        ],
        "recommended_action": "Save a personal Comic Craft Palette (`favorite_traditions` + `banned_defaults`) in `comic-pages/taste-matrix.json`.",
    },
    {
        "id": "latin-nightlife-and-faithful-posters",
        "label": "Moody Nightlife Flyers & Faithful Print Deslopify",
        "keywords": ["salsa", "flyer", "poster", "club", "amor", "deslop", "slop", "brochure", "editorial", "korean bbq", "print"],
        "requires_any_anchor": ["salsa", "flyer", "poster", "deslop", "club"],
        "elevation_moves": [
            "Preserve nocturnal atmosphere and authentic neighborhood warmth while stripping synthetic plastic sheen and stock-photo cutouts.",
            "Treat every event fact (cover, venue, perks, time) as an immutable anchor while upgrading typography to real 2–3 font print hierarchy.",
            "Next high-leverage unlock: pair pixel-level watermark removal / inpainting with faithful typography restoration.",
        ],
        "recommended_action": "Promote `faithful-print-posters` as a settled regression-guarded preset inside `deslopify`.",
    },
    {
        "id": "groove-and-pocket-bass",
        "label": "Pocket-Driven Bass Practice (Funk / Cumbia / Ghost Notes)",
        "keywords": ["bass", "groove", "funk", "cumbia", "ghost", "fretboard", "lyria", "bpm", "pocket", "tumbao", "slap", "syncopation"],
        "requires_any_anchor": ["bass", "fretboard", "lyria", "tumbao", "cumbia"],
        "elevation_moves": [
            "Lead every practice card with a 10-second SVG neck snapshot + Easy/Main/Stretch gears so hands touch strings immediately.",
            "Prioritize dead-note right/left-hand muting feel and drums-only Track B space (40–250Hz open) over academic scale dumps.",
            "Track personal target BPM ladders & favorite grooves across sessions to auto-step tempos upward week by week.",
        ],
        "recommended_action": "Add a personal Groove Progression Log (`favorite_keys`, `bpm_ceiling`) feeding `bass-practice` gears.",
    },
    {
        "id": "americas-regional-spanish",
        "label": "Non-1-to-1 Americas Spanish (Rioplatense / Central America / MX / CO)",
        "keywords": ["spanish", "palta", "zapallo", "ayote", "argentin", "central america", "regional", "vegetable", "produce", "chauchas", "elote", "choclo"],
        "requires_any_anchor": ["spanish", "palta", "zapallo", "ayote", "regional", "produce"],
        "elevation_moves": [
            "Always foreground Rioplatense (AR/UY) and Central American splits alongside MX/CO/ES before offering a neutral gloss.",
            "Flag culinary & botanical false friends (`torta`, `cilantro/culantro`, `poroto/frijol`, `zapallo/calabaza/ayote`) visually up front.",
            "Grow a user-specific kitchen & market glossary from past lookups so recurring ingredients get instant 1-glance recall.",
        ],
        "recommended_action": "Maintain a pinned `AR + Central America` default column order in `regional-es-en`.",
    },
]


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Z\u00C0-\u024F0-9'-]{3,}", text.lower())
    return [w for w in words if w not in STOPWORDS and not w.isdigit()]


def _collect_run_records(chamuyazos_root: pathlib.Path, extra_runs: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for sub in ("flow", "memory"):
        folder = chamuyazos_root / "data" / sub
        if not folder.exists():
            continue
        for p in sorted(folder.glob("*.jsonl")):
            if p.name in ("evicted.jsonl", "negative-evolution.jsonl"):
                continue
            for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    row = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                text_parts = [
                    str(row.get("purpose", "")),
                    str(row.get("note", "")),
                    str(row.get("lesson", "")),
                    str(row.get("prompt", "")),
                    str(row.get("detail", "")),
                    str(row.get("summary", "")),
                ]
                combined = " ".join(t for t in text_parts if t).strip()
                if len(combined) < 8:
                    continue
                records.append({
                    "source": f"{sub}/{p.name}",
                    "skill": str(row.get("skill", p.stem)).strip() or "chamuyo",
                    "signal": str(row.get("signal", row.get("event", "run"))),
                    "ts": str(row.get("ts", "")),
                    "text": combined,
                })

    for item in extra_runs or []:
        text = str(item.get("prompt") or item.get("text") or item.get("purpose") or item.get("note") or "").strip()
        if text:
            records.append({
                "source": str(item.get("source", "user-history")),
                "skill": str(item.get("skill", "story-sparks")),
                "signal": str(item.get("signal", "run")),
                "ts": str(item.get("ts", datetime.now(timezone.utc).isoformat())),
                "text": text,
            })
    return records


def mine_taste_profiles(
    chamuyazos_root: pathlib.Path = DEFAULT_CHAMUYAZOS,
    *,
    extra_runs: list[dict[str, Any]] | None = None,
    min_cluster_runs: int = 2,
    deep_specialization_threshold: int = 10,
) -> dict[str, Any]:
    """Mine historical runs to detect recurring user taste clusters and propose deep craft upgrades.

    Works on BOTH curated creative/practical clusters AND dynamically discovered high-frequency
    bigrams (so if 20 'wuxia future' or 'submerged baroque heist' prompts come through, it catches
    them automatically and generates an actionable Taste Elevation Proposal).
    """
    records = _collect_run_records(chamuyazos_root, extra_runs=extra_runs)
    clusters: list[dict[str, Any]] = []
    matched_indices: set[int] = set()

    # 1. Match curated high-craft taste clusters
    for spec in KNOWN_TASTE_CLUSTERS:
        hits: list[dict[str, Any]] = []
        skills_seen: Counter[str] = Counter()
        steers = 0
        for idx, rec in enumerate(records):
            low = rec["text"].lower()
            has_anchor = any(a in low for a in spec["requires_any_anchor"])
            kw_hits = sum(1 for k in spec["keywords"] if k in low)
            if has_anchor and kw_hits >= 1:
                hits.append(rec)
                matched_indices.add(idx)
                skills_seen[rec["skill"]] += 1
                if rec["signal"] in ("steer", "regen", "abort"):
                    steers += 1
        if len(hits) >= min_cluster_runs:
            count = len(hits)
            tier = (
                "deep-specialization-ready"
                if count >= deep_specialization_threshold
                else ("emerging-taste-profile" if count >= 3 else "early-signal")
            )
            prompt_question = (
                f"You've run {count} sessions around '{spec['label']}' "
                f"({', '.join(k for k, _ in skills_seen.most_common(3))}). "
                f"Want to sharpen this taste profile with bespoke craft rules, banned clichés, and a reusable preset?"
            )
            clusters.append({
                "id": spec["id"],
                "label": spec["label"],
                "run_count": count,
                "share_pct": round((count / max(1, len(records))) * 100, 1),
                "tier": tier,
                "skills": [k for k, _ in skills_seen.most_common(4)],
                "steer_count": steers,
                "sample_prompts": [h["text"][:140] for h in hits[:3]],
                "proactive_question": prompt_question,
                "elevation_moves": spec["elevation_moves"],
                "recommended_action": spec["recommended_action"],
                "discovery_kind": "curated-cluster",
            })

    # 2. Dynamic emergent bigram cluster discovery on unmatched (or super-frequent) runs!
    bigram_hits: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for idx, rec in enumerate(records):
        if idx in matched_indices:
            continue
        toks = _tokenize(rec["text"])
        seen_in_rec: set[str] = set()
        for a, b in zip(toks, toks[1:]):
            if a == b:
                continue
            bg = f"{a} {b}"
            if bg not in seen_in_rec:
                seen_in_rec.add(bg)
                bigram_hits[bg].append(rec)

    top_emergent = sorted(bigram_hits.items(), key=lambda kv: -len(kv[1]))
    used_words: set[str] = set()
    for bg, hits in top_emergent:
        if len(hits) < max(3, min_cluster_runs):
            break
        w1, w2 = bg.split(" ", 1)
        if w1 in used_words or w2 in used_words:
            continue
        used_words.update((w1, w2))
        skills_seen = Counter(h["skill"] for h in hits)
        count = len(hits)
        tier = "deep-specialization-ready" if count >= deep_specialization_threshold else "emerging-taste-profile"
        label = f"Emergent Motif: {bg.title()}"
        clusters.append({
            "id": f"emergent-{re.sub(r'[^a-z0-9]+', '-', bg)}",
            "label": label,
            "run_count": count,
            "share_pct": round((count / max(1, len(records))) * 100, 1),
            "tier": tier,
            "skills": [k for k, _ in skills_seen.most_common(3)],
            "steer_count": sum(1 for h in hits if h["signal"] in ("steer", "regen", "abort")),
            "sample_prompts": [h["text"][:140] for h in hits[:3]],
            "proactive_question": (
                f"'{bg}' showed up across {count} past runs ({', '.join(skills_seen)}). "
                f"Should we build a specialized craft sheet & anti-cliché guide to make '{bg}' outputs radically sharper?"
            ),
            "elevation_moves": [
                f"Audit the last {min(count, 10)} '{bg}' outputs for repeated tropes and build a targeted cliché banlist.",
                f"Extract 3–5 concrete physical/sensory craft cues unique to '{bg}' into a reusable reference card.",
                f"Test a specialized '{bg}' taste preset via cheap T1 micro-probes before promoting to default.",
            ],
            "recommended_action": f"Distill a `{re.sub(r'[^a-z0-9]+', '-', bg)}` Taste Preset for {', '.join(skills_seen)}.",
            "discovery_kind": "emergent-ngram",
        })
        if len(clusters) >= 8:
            break

    clusters.sort(key=lambda c: (-c["run_count"], c["id"]))
    return {
        "schema": "chamuyador.taste_profiles.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "records_mined": len(records),
        "clusters_detected": len(clusters),
        "deep_specialization_ready_count": sum(1 for c in clusters if c["tier"] == "deep-specialization-ready"),
        "clusters": clusters,
    }
