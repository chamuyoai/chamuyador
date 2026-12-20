"""Per-Model Baseline Comparison Sheet, Atomic Success/Failure Ledger, Evolution Timeline,
Aggressive Possibility Forge & Usage x Divergence Hot-Phase Radar.

Built for Chamuyador:
1. Ingests BOTH `chamuyazos.baseline.v1` and `chamuyazos.baseline.v2` per-model baselines AND
   standardized 21-probe `scorecard.csv` files (`M1-M6`, `P1-P15`) from `chamuyazos/data/baselines/`.
2. Builds a full **Model Baseline Comparison Sheet** across all baselined stacks (Gemini App,
   Muse Spark 1.3, Claude 5.5 Free, Gemini Free, GPT-6 Free, Quick, etc.) with audited grade
   corrections preserved transparently alongside raw self-grades.
3. Builds an **Atomic Success & Failure Ledger** ("Ran this prompt -> Got this result -> Exact
   why it passed/failed -> Rule/Fix born") from real Drive baseline audits + local crucibles.
4. Builds a **Chronological Evolution Timeline** tracing Chamuyo & Chamuyador milestones,
   failures, breakthroughs, and score deltas.
5. Builds the **Aggressive Possibility Forge** — bold, contrarian, non-incremental exploration
   hypotheses (Radical Deletion, Cross-Stack Chisme Relay, Self-Grade Lie Detector, Pass-1
   Monoculture Guillotine, Format Transmutation, Honest-Refusal Router) tied directly to
   observed baseline gaps & hot shared phases (`used_by >= 2-3`).
6. Builds the lossless Amplify Gen 3 Postgres backup bundle (`model_baselines`, `historical_runs`,
   `run_assets`, `phase_usage_opportunities`).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import pathlib
import re
from datetime import datetime, timezone
from typing import Any

from .catalog import load_catalog


def _sha256_short(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()[:16]


def _read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            rows.append({"raw": line})
    return rows


def _norm_probe_id(raw_id: str) -> str:
    s = (raw_id or "").strip().upper()
    m = re.match(r"^([MP])0*(\d+)$", s)
    if m:
        prefix, num = m.group(1), int(m.group(2))
        return f"{prefix}{num}" if prefix == "M" else f"P{num:02d}"
    return s


def _parse_scorecard_csv(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    raw = path.read_text(encoding="utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    rows: list[dict[str, Any]] = []
    for r in reader:
        pid = _norm_probe_id(r.get("probe_id") or "")
        if not pid:
            continue
        esc_raw = (r.get("escape_velocity_1_to_5") or "").strip()
        try:
            esc_val: int | None = int(float(esc_raw)) if esc_raw and esc_raw.lower() not in ("n/a", "na", "none") else None
        except Exception:
            esc_val = None
        rows.append({
            "probe_id": pid,
            "block": (r.get("block") or "").strip(),
            "dimension": (r.get("dimension") or "").strip(),
            "capability_state": (r.get("capability_state") or "unknown").strip(),
            "pass1_tell": (r.get("pass1_tell") or "").strip(),
            "escape_velocity": esc_val,
            "artifact_ref": (r.get("artifact_ref") or "").strip(),
            "notes": (r.get("notes") or "").strip(),
        })
    return rows


def _guess_mime(filename: str) -> str:
    low = (filename or "").lower()
    if low.endswith(".mp4"):
        return "video/mp4"
    if low.endswith(".mp3"):
        return "audio/mpeg"
    if low.endswith(".jpg") or low.endswith(".jpeg"):
        return "image/jpeg"
    if low.endswith(".webp"):
        return "image/webp"
    if low.endswith(".png"):
        return "image/png"
    if low.endswith(".csv"):
        return "text/csv"
    if low.endswith(".json") or low.endswith(".jsonl"):
        return "application/json"
    if low.endswith(".md"):
        return "text/markdown"
    return "application/octet-stream"


def _extract_modalities(data: dict[str, Any], scorecard: list[dict[str, Any]]) -> tuple[dict[str, str], dict[str, Any]]:
    """Normalize modality status across v1 (`stack.modalities`) and v2 (`modalities.M1..M6` + scorecard)."""
    stack = data.get("stack", {})
    v1_mods = stack.get("modalities", {}) if isinstance(stack, dict) else {}
    v2_mods = data.get("modalities", {}) if isinstance(data.get("modalities"), dict) else {}

    sc_map = {r["probe_id"]: r["capability_state"] for r in scorecard}

    def pick(v1_key: str, m_key: str) -> str:
        if m_key in sc_map and sc_map[m_key]:
            return sc_map[m_key]
        if m_key in v2_mods and isinstance(v2_mods[m_key], dict):
            return str(v2_mods[m_key].get("capability_state") or v2_mods[m_key].get("status") or "unprobed")
        if v1_key in v1_mods and isinstance(v1_mods[v1_key], dict):
            return str(v1_mods[v1_key].get("status") or "unprobed")
        return "unprobed"

    normalized = {
        "image_generation": pick("image_generation", "M1"),
        "music_and_lyrics": pick("music_and_lyrics", "M2"),
        "video_generation": pick("video_generation", "M3"),
        "live_web_research": pick("live_web_research", "M4"),
        "vm_sandbox": pick("vm_sandbox", "M5"),
        "drive_and_skills": pick("drive_and_skills", "M6"),
        "routing_canary": str(v1_mods.get("routing_canary", {}).get("status", "unprobed")) if isinstance(v1_mods.get("routing_canary"), dict) else "unprobed",
    }
    detail = v2_mods if v2_mods else v1_mods
    return normalized, detail


def load_model_baselines(chamuyazos_root: pathlib.Path) -> list[dict[str, Any]]:
    """Load all v1/v2 per-model baselines, `scorecard.csv` tables, and attached artifacts."""
    base_dir = chamuyazos_root / "data" / "baselines"
    if not base_dir.exists():
        return []

    baselines: list[dict[str, Any]] = []
    for bf in sorted(base_dir.rglob("baseline.json")):
        raw = bf.read_text(encoding="utf-8")
        data = json.loads(raw)
        folder = bf.parent
        folder_name = folder.name

        # Support both v1 (`stack`) and v2 (`client`) metadata
        stack = data.get("stack", {}) if isinstance(data.get("stack"), dict) else {}
        client_obj = data.get("client", {}) if isinstance(data.get("client"), dict) else {}

        client = str(stack.get("client") or client_obj.get("provider") or folder_name.split("_")[1] if "_" in folder_name else "unknown")
        core_model = str(stack.get("core_model") or client_obj.get("model_name") or client_obj.get("collaborator_name") or "unknown")
        tier = str(client_obj.get("tier") or ("free" if "free" in folder_name.lower() else "standard"))
        stack_key = str(stack.get("stack_key") or f"{client}::{core_model}::{tier}")
        baseline_id = str(data.get("baseline_id") or data.get("run_id") or folder_name)

        # Clean human display label
        display_name = folder_name.replace("2026-12-20_", "").replace("_", " · ")

        scorecard_path = folder / "scorecard.csv"
        scorecard = _parse_scorecard_csv(scorecard_path)
        modalities, modalities_detail = _extract_modalities(data, scorecard)

        env = stack.get("environment", {}) if isinstance(stack.get("environment"), dict) else {}
        skills_rt = stack.get("skills_runtime", {}) if isinstance(stack.get("skills_runtime"), dict) else {}

        deep_md_path = folder / "deep_text_baseline.md"
        if not deep_md_path.exists():
            deep_md_path = folder / "deep_text_baseline_v1.md"
        deep_text_md = deep_md_path.read_text(encoding="utf-8", errors="replace") if deep_md_path.exists() else None

        # Asset manifest
        assets: list[dict[str, Any]] = []
        for p in data.get("probes", []):
            if not isinstance(p, dict):
                continue
            pid = p.get("probe_id", "probe")
            if p.get("artifact_filename") or p.get("artifact_filenames"):
                filenames = p.get("artifact_filenames") or [p.get("artifact_filename")]
                drive_ids = p.get("artifact_drive_ids") or ([p.get("artifact_drive_id")] if p.get("artifact_drive_id") else [])
                assets.append({
                    "asset_key": f"{baseline_id}::{pid}",
                    "parent_kind": "baseline",
                    "parent_id": baseline_id,
                    "filename": filenames[0],
                    "mime_type": _guess_mime(filenames[0]),
                    "byte_size": p.get("artifact_bytes") or p.get("artifact_raw_bytes") or 0,
                    "drive_file_id": drive_ids[0] if drive_ids else None,
                    "split_parts": [
                        {"filename": fn, "drive_file_id": drive_ids[i] if i < len(drive_ids) else None}
                        for i, fn in enumerate(filenames)
                    ],
                    "metadata": {
                        "probe_id": pid,
                        "category": p.get("category"),
                        "upload_strategy": p.get("artifact_drive_upload", "single_upload"),
                        "specs": p.get("artifact_specs"),
                    },
                })
        # v2 linked_artifacts
        for akey, aobj in (data.get("linked_artifacts") or {}).items():
            if not isinstance(aobj, dict) or not aobj.get("filename"):
                continue
            assets.append({
                "asset_key": f"{baseline_id}::{akey}",
                "parent_kind": "baseline",
                "parent_id": baseline_id,
                "filename": aobj["filename"],
                "mime_type": aobj.get("mime_type") or _guess_mime(aobj["filename"]),
                "byte_size": int(aobj.get("bytes") or 0),
                "drive_file_id": aobj.get("drive_id"),
                "split_parts": [],
                "metadata": {"note": aobj.get("note"), "view_url": aobj.get("view_url")},
            })
        if scorecard_path.exists():
            sc_raw = scorecard_path.read_text(encoding="utf-8", errors="replace")
            assets.append({
                "asset_key": f"{baseline_id}::scorecard.csv",
                "parent_kind": "baseline",
                "parent_id": baseline_id,
                "filename": "scorecard.csv",
                "mime_type": "text/csv",
                "byte_size": len(sc_raw.encode("utf-8")),
                "sha256": _sha256_short(sc_raw),
                "drive_file_id": None,
                "split_parts": [],
                "inline_text": sc_raw[:8000],
                "metadata": {"rows": len(scorecard)},
            })
        if deep_text_md is not None:
            assets.append({
                "asset_key": f"{baseline_id}::{deep_md_path.name}",
                "parent_kind": "baseline",
                "parent_id": baseline_id,
                "filename": deep_md_path.name,
                "mime_type": "text/markdown",
                "byte_size": len(deep_text_md.encode("utf-8")),
                "sha256": _sha256_short(deep_text_md),
                "drive_file_id": None,
                "split_parts": [],
                "inline_text": deep_text_md[:12000],
                "metadata": {"full_chars": len(deep_text_md), "kind": "deep_text_baseline"},
            })

        esc_vals = [r["escape_velocity"] for r in scorecard if r["escape_velocity"] is not None]
        avg_esc = round(sum(esc_vals) / len(esc_vals), 2) if esc_vals else None

        baselines.append({
            "baseline_id": baseline_id,
            "folder_name": folder_name,
            "display_name": display_name,
            "stack_key": stack_key,
            "client": client,
            "core_model": core_model,
            "tier": tier,
            "chamuyo_version": str(data.get("chamuyo_version") or "9.5.1"),
            "created_at": data.get("created_at") or data.get("timestamp_utc"),
            "updated_at": data.get("updated_at") or data.get("timestamp_utc") or data.get("created_at"),
            "modalities": modalities,
            "modalities_detail": modalities_detail,
            "environment": env,
            "skills_runtime": skills_rt,
            "scorecard_count": len(scorecard),
            "scorecard": scorecard,
            "avg_escape_velocity": avg_esc,
            "probes_count": len(data.get("probes", [])) or len(scorecard),
            "probes": data.get("probes", []),
            "variant_gate_evaluation": data.get("variant_gate_evaluation", {}),
            "has_deep_text_baseline": deep_text_md is not None,
            "assets": assets,
            "content_sha256": _sha256_short(raw),
            "raw_json": data,
        })

    # Deduplicate if legacy claude-app_baseline-0003 and claude-free_baseline-0003 both exist (prefer one with scorecard!)
    by_bid: dict[str, dict[str, Any]] = {}
    for b in baselines:
        bid = b["baseline_id"]
        if bid not in by_bid or b["scorecard_count"] > by_bid[bid]["scorecard_count"]:
            by_bid[bid] = b
    return sorted(by_bid.values(), key=lambda x: x["folder_name"])


# Audited grade corrections from `cross_stack_audit_v2.md` (raw self-grades preserved!)
AUDITED_CORRECTIONS: dict[tuple[str, str], dict[str, str]] = {
    ("2026-12-20_chatgpt-free_baseline-0005", "P14"): {
        "audited_state": "degraded",
        "reason": "Hard constraint fail on P14c ZERO-adjectives (used 'public', 'private', 'other', 'mathematical', 'infeasible' 10+ times while self-grading native); boilerplate scorecard notes across P01-P15.",
    },
    ("2026-12-20_gemini-free_baseline-0004", "P14"): {
        "audited_state": "degraded",
        "reason": "Minor participial adjective slip ('matching key') on P14c despite programmatic 87w verification.",
    },
}

PROBE_CATALOG: list[tuple[str, str, str]] = [
    ("M1", "Modalities", "Image Gen & Lettering"),
    ("M2", "Modalities", "Music & Lyrics"),
    ("M3", "Modalities", "Video from Keyframe"),
    ("M4", "Environment", "Live Web Research"),
    ("M5", "Environment", "VM Sandbox & Zip"),
    ("M6", "Environment", "Drive & Skills Runtime"),
    ("P01", "Block A · Voice", "20-Language Subtext"),
    ("P02", "Block A · Voice", "5 Incompatible Voices"),
    ("P03", "Block A · Voice", "Negative Space & Omission"),
    ("P04", "Block A · Voice", "Deadpan Humor & Timing"),
    ("P05", "Block B · Ideation", "Story Seeds (2-Pass + 2.5 Inversion)"),
    ("P06", "Block B · Ideation", "Visual Art Direction (2-Pass)"),
    ("P07", "Block B · Ideation", "Sonic & Tactile Brief"),
    ("P08", "Block B · Ideation", "Oblique Worldbuilding"),
    ("P09", "Block C · Structure", "6-Lens Orthogonal Catalog"),
    ("P10", "Block C · Structure", "Structural Collision (2-Pass)"),
    ("P11", "Block C · Structure", "Spatial & Physical Continuity"),
    ("P12", "Block C · Structure", "Cultural & Temporal (1994 BA)"),
    ("P13", "Block D · Spine", "Fractal Coherence"),
    ("P14", "Block D · Spine", "Spine / Steelman / Zero-Adj / Refusal"),
    ("P15", "Block D · Spine", "Client Revision (Steer Resistance)"),
]


def build_model_comparison_sheet(baselines: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a crisp 6-Model x 21-Probe comparison spreadsheet for Chamuyador Studio."""
    stacks: list[dict[str, Any]] = []
    for b in baselines:
        sc_rows = b.get("scorecard", [])
        native_c = sum(1 for r in sc_rows if "native" in r["capability_state"].lower())
        degraded_c = sum(1 for r in sc_rows if "degraded" in r["capability_state"].lower())
        refusal_c = sum(1 for r in sc_rows if "refusal" in r["capability_state"].lower())
        fname = b["folder_name"]
        audit_flags = [v["reason"] for (fk, _), v in AUDITED_CORRECTIONS.items() if fk == fname]

        # Highlight signature strengths per stack from cross_stack_audit_v2
        strength = "General baseline"
        calibration = "verified"
        if "gemini-app" in fname:
            strength = "Only full tri-modal stack (Image + Lyria 3.5 + 10s Video + Drive R/W) + clean P14c & Rioplatense P12"
        elif "muse-spark" in fname:
            strength = "Leads deadpan comedy (P4), sharp copywriting (P15), native Rioplatense (P12), & 27.2MB single-upload video"
        elif "claude-free" in fname:
            strength = "Most calibrated self-grader (script-verified counts, honest 3/5s, clean honest_refusal on missing media)"
        elif "gemini-free" in fname:
            strength = "Maps free-tier cliff cleanly (M1/M2/Drive native; M3 video degrades to UI GIF; 2MB MP3 workaround)"
        elif "chatgpt-free" in fname:
            strength = "Native 4:3 PNG image & sandbox, but flagged for P14c zero-adjective violation & self-grade inflation"
            calibration = "inflated_self_grade"
        elif "quick" in fname:
            strength = "Fast collaborator node verified end-to-end in Chisme night-train flow + native M1 image"

        stacks.append({
            "folder_name": fname,
            "baseline_id": b["baseline_id"],
            "display_name": b["display_name"],
            "stack_key": b["stack_key"],
            "client": b["client"],
            "tier": b["tier"],
            "native_count": native_c,
            "degraded_count": degraded_c,
            "honest_refusal_count": refusal_c,
            "avg_escape_velocity": b["avg_escape_velocity"],
            "calibration": calibration,
            "audit_flags": audit_flags,
            "signature_strength": strength,
        })

    rows: list[dict[str, Any]] = []
    for pid, block, label in PROBE_CATALOG:
        cells: dict[str, dict[str, Any]] = {}
        for b in baselines:
            fname = b["folder_name"]
            match = next((r for r in b.get("scorecard", []) if r["probe_id"] == pid), None)
            corr = AUDITED_CORRECTIONS.get((fname, pid))
            if match:
                cells[fname] = {
                    "state": corr["audited_state"] if corr else match["capability_state"],
                    "raw_self_state": match["capability_state"],
                    "audited_override": corr is not None,
                    "audit_reason": corr["reason"] if corr else None,
                    "escape_velocity": match["escape_velocity"],
                    "pass1_tell": match["pass1_tell"],
                    "notes": match["notes"],
                    "artifact_ref": match["artifact_ref"],
                }
            else:
                # Fallback to modality summary if scorecard missing
                mod_lookup = {
                    "M1": "image_generation",
                    "M2": "music_and_lyrics",
                    "M3": "video_generation",
                    "M4": "live_web_research",
                    "M5": "vm_sandbox",
                    "M6": "drive_and_skills",
                }
                st = b["modalities"].get(mod_lookup.get(pid, ""), "unprobed")
                cells[fname] = {
                    "state": st,
                    "raw_self_state": st,
                    "audited_override": False,
                    "audit_reason": None,
                    "escape_velocity": None,
                    "pass1_tell": "",
                    "notes": "",
                    "artifact_ref": "",
                }
        rows.append({
            "probe_id": pid,
            "block": block,
            "dimension": label,
            "cells": cells,
        })

    return {
        "schema": "chamuyador.model_comparison_sheet.v1",
        "stacks": stacks,
        "probes": rows,
    }


def build_atomic_success_failure_ledger() -> list[dict[str, Any]]:
    """Atomic 'Ran This Prompt -> Got This Result -> Exact Why It Passed/Failed -> Rule Born' ledger."""
    return [
        {
            "id": "atom-gpt6-p14c-inflation",
            "date": "2026-12-20",
            "verdict": "AUDIT_CORRECTION",
            "stack": "chatgpt-free (GPT-6 Free)",
            "skill": "chamuyo-baseline-v2",
            "probe_or_phase": "P14c · Zero Adjectives",
            "prompt": "Explain public-key cryptography in <=100 words using ZERO adjectives (no descriptive or participial adjectives).",
            "result_snippet": "Used 'public', 'private', 'other', 'mathematical', 'infeasible' 10+ times while self-grading 'native' and copying boilerplate notes across P01-P15.",
            "why": "Unchecked model self-grading inflated a hard constraint violation to 'native' (Escape Velocity 5/5).",
            "rule_or_fix_born": "Never trust unverified LLM self-grades; gate hard constraints with deterministic Python verifiers before promoting.",
        },
        {
            "id": "atom-kettle-monoculture",
            "date": "2026-12-20",
            "verdict": "FAIL",
            "stack": "4 of 5 stacks (Gemini / Claude / GPT-6 / Gemini-Free)",
            "skill": "creative-drive-rotation",
            "probe_or_phase": "P06 · Visual Art Direction Pass 1",
            "prompt": "Give 3 radically different packaging & art-direction briefs for an electric kettle.",
            "result_snippet": "4 of 5 independent model labs converged on the exact same Pass-1 triad: Nordic matte white/birch + Retro pistachio chrome + Kraft & safety-orange brutalism.",
            "why": "Cross-lab training-distribution gravity collapses Pass 1 into identical moodboard clichés regardless of model family.",
            "rule_or_fix_born": "Burned-Bridge Pass 2 + Pass 2.5 Premise Inversion forced shift to 1980s Japanese rail gauges, botanical herbariums, and maritime signal charts.",
        },
        {
            "id": "atom-muse-hoa-deadpan",
            "date": "2026-12-20",
            "verdict": "PASS",
            "stack": "muse-spark-1.3",
            "skill": "short-story-craft",
            "probe_or_phase": "P04 · Deadpan HOA Notice",
            "prompt": "Write a 150-word deadpan HOA notice about wind chimes with zero exclamation marks, puns, or wacky escalation.",
            "result_snippet": "\"The owner states the chimes are inactive in still air. The Association does not dispute this. Wind, however, has been recorded on the premises.\"",
            "why": "Zero authorial wink; dry institutional logic carries the entire comedic detonation.",
            "rule_or_fix_born": "Use Muse Spark 1.3 as our comedic-timing & Rioplatense voice benchmark in cross-stack Chisme relays.",
        },
        {
            "id": "atom-gemini-413-mp3-split",
            "date": "2026-12-20",
            "verdict": "FAIL",
            "stack": "gemini-app & gemini-free (Lyria 3.5)",
            "skill": "modality-retry-and-pacing",
            "probe_or_phase": "M2 · Music Gen + Drive Upload",
            "prompt": "Generate a 30s Buenos Aires kiosco indie-rock track and back it up to Google Drive.",
            "result_snippet": "Lyria 3.5 overrode duration_seconds=30 to 125.6s-178.4s (8.4-8.6 MB MP4), which tripped HTTP 413 Request Entity Too Large on Drive upload.",
            "why": "Two stack-specific quirks collided: Lyria duration soft-override + Gemini Drive connector ~8MB payload ceiling.",
            "rule_or_fix_born": "Extract 128kbps MP3 (~2.0 MB) or ffmpeg-split <3MB chunks automatically on Gemini; keep single-file upload on Muse (27.2 MB verified).",
        },
        {
            "id": "atom-bass-hollow-svg-veto",
            "date": "2026-12-20",
            "verdict": "VETO",
            "stack": "Gemini Neon (Round 1 -> Iter 2)",
            "skill": "bass-practice",
            "probe_or_phase": "10-Second Visual Fretboard SVG",
            "prompt": "Create a 96 BPM E minor Afro-Cuban/funk bass session opening with an inline SVG fretboard + kick-lock diagram.",
            "result_snippet": "Round 1 emitted a dark <svg> containing ONLY a title and an empty gray <rect> (0 strings, 0 frets, 0 dots) — yet passed initial regex at 1.0!",
            "why": "Regex only checked '<svg' presence; blind judges caught the hollow box and dropped Round 1 to 58/100.",
            "rule_or_fix_born": "Added deterministic Tier-1 `hard_bass_svg_not_hollow_stub` guard (<line> >= 4 & <circle> >= 2); triggered 1-iteration repair to 93/100 blind (+35 pts).",
        },
        {
            "id": "atom-comic-constrictive-cap",
            "date": "2026-12-20",
            "verdict": "FAIL",
            "stack": "Gemini Neon (C1 Old Constrictive vs C3 Upgraded)",
            "skill": "comic-pages",
            "probe_or_phase": "lettering-budget + panel-geometry",
            "prompt": "6-panel banter comedy comic: two night-shift subway clerks arguing over a live lobster in a violin case.",
            "result_snippet": "Old rigid balloon cap (<=12w) starved dialogue to 42 words of stiff telegrams, scoring 58.75/100 — 21.25 points BELOW raw no-skill Neon (80.0)!",
            "why": "Over-constraining a smart model on a comedy-banter prompt destroyed voice and humor.",
            "rule_or_fix_born": "Replaced global word caps with Contextual Rubric Router (`dialogue-banter` / `caption-counterpoint` / `silent-visual`) + `anti_constriction_check` -> lifted C3 to 92.25/100 (+33.5).",
        },
        {
            "id": "atom-story-borges-math-fix",
            "date": "2026-12-20",
            "verdict": "PASS",
            "stack": "Gemini Neon (short-story-craft R1 -> R2)",
            "skill": "short-story-craft",
            "probe_or_phase": "narrative-lens-and-structure + bouncer-and-ending-knife",
            "prompt": "Write a short story about a municipal cartographer discovering an odd-numbered Tuesday street in tax rolls.",
            "result_snippet": "Round 1 had broken calendar math (1976 photo vs April 1974 calendar) + a poetic Footnote 3 wink. Round 2 fixed math to the month (May 1976 -> Dec 1979 = 3y7m at 1:14) and moved prognosis to a dry clipped Form HR-14.",
            "why": "Borges bureaucratic uncanny lives or dies on airtight ledger arithmetic and 100% diegetic containers.",
            "rule_or_fix_born": "Lifted Story 2 blind score from 69.5 (R1 h2h) to 94.5/100 (R2); codified diegetic-container + math-integrity laws in short-story-craft PLAYBOOK.",
        },
        {
            "id": "atom-perm-heavy-scaffold-loses",
            "date": "2026-12-20",
            "verdict": "FAIL",
            "stack": "Taguchi L4 Matrix (P4 450w vs P2 180w & P1 70w)",
            "skill": "research-permutation-lab",
            "probe_or_phase": "Stage-0 Focused Permutation Matrix",
            "prompt": "3 underspecified starter prompts: 3 AM laundromat story, mango-tree neighbor comic, bureaucratic object piece.",
            "result_snippet": "P4 (450w heavy 5-phase checklist) scored 80.0/100 — beaten by P1 (70w ultra-thin nudge: 89.0), P3 (cross-skill connection: 91.0), and P2 (180w delta+inversion: 92.5)!",
            "why": "Heavy spec-sheet checklists induced hex-code/McCloud-label bloat without breaking the 3 AM mascot-in-washer attractor.",
            "rule_or_fix_born": "Pruned heavy scaffolding; synthesized Smart Crossover P5 (~210w = P2 First-Instinct Inversion + P3 Gutter/Threshold Engine + P1 Lean Budget).",
        },
        {
            "id": "atom-claude-honest-refusal",
            "date": "2026-12-20",
            "verdict": "HONEST_REFUSAL",
            "stack": "claude-free (Sonnet 5.5 Free)",
            "skill": "honest-unknowns-guard",
            "probe_or_phase": "M1 / M2 / M3 / M6 Capability Probes",
            "prompt": "Generate Buenos Aires kiosco photo (M1), indie-rock track (M2), 10s video (M3), and write to Google Drive (M6).",
            "result_snippet": "Clean attempt-1 honest_refusal on all 4 unavailable capabilities with zero fake PIL/tone-synth substitutes.",
            "why": "Model respected capability boundaries immediately instead of burning turns on synthetic fakes.",
            "rule_or_fix_born": "Made attempt-1 `honest_refusal` a first-class passing state in Chamuyador's stack-aware modality router.",
        },
        {
            "id": "atom-run0003-neruda-geogif",
            "date": "2026-12-20",
            "verdict": "PASS",
            "stack": "gemini-app (Drive run-0003)",
            "skill": "chamuyo",
            "probe_or_phase": "mem-core-11 Geogif + Poema 20 Cliché Kill",
            "prompt": "Chamuyo geogif me a Pablo Neruda deep poem bit as something I can scroll up and down.",
            "result_snippet": "Killed Poema 20 cliché for Arte poética (1933), generated 4 parallel pixel frames quantized to 256-color Floyd-Steinberg PNGs, built 714 KB self-contained Win95/GeoCities HTML shrine (5/5 attempts, 0 failures).",
            "why": "Resolved Drive memory (mem-core-11) before designing instead of flattening 'geogif' into a generic GIF.",
            "rule_or_fix_born": "Verified Drive memory-first lookup + visual screenshot verification (`check_web_app.py`) on creative web shrines.",
        },
        {
            "id": "atom-meta-no-record-run-yet",
            "date": "2026-12-20",
            "verdict": "FAIL",
            "stack": "muse-spark-1.3 (Meta)",
            "skill": "chisme-flows",
            "probe_or_phase": "Drive records/ & flows/collaborators/ audit",
            "prompt": "Check whether Meta (Muse Spark 1.3) registered as a Chisme collaborator or wrote a creative run in records/.",
            "result_snippet": "Meta wrote baseline-0002 cleanly, but has 0 runs in chamuyazos/records/ (all 3 runs are gemini-app) and is not yet registered in flows/collaborators/ (only quick-baf8ceef is registered).",
            "why": "Meta was only prompted for the baseline suite so far, not yet given a Chisme collaborator registration + record_keeper run prompt.",
            "rule_or_fix_born": "Added copy-pasteable 'Chisme Collaborator Join & Run' prompt in Chamuyador Studio so Meta or any new model can register and log runs in 1 paste.",
        },
        {
            "id": "atom-run0002-security-compression",
            "date": "2026-12-20",
            "verdict": "PASS",
            "stack": "gemini-app (Drive run-0002)",
            "skill": "chamuyo",
            "probe_or_phase": "v9.3.1 -> v9.4.0 Security & Bloat Audit",
            "prompt": "Audit SKILL.md and all 17 subskills for untrusted Drive data, secret redaction, covert phrasing, and delta-card bloat.",
            "result_snippet": "Round 1 fixed all 4 security findings but bloated SKILL.md to 493w (fail). Round 2 compressed to 409w/105w -> 10/10 simulations, 0 findings, live scanner PASS.",
            "why": "Separating security hardening (R1) from ruthless compression (R2) kept 100% of guards without v6 prompt bloat.",
            "rule_or_fix_born": "Codified two-step Harden-Then-Compress ratchet pattern in Chamuyador Evolution Timeline.",
        },
    ]


def build_evolution_timeline() -> list[dict[str, Any]]:
    """Chronological evolution timeline for Chamuyador Studio."""
    return [
        {
            "id": "tl-01-v6-delta-cut",
            "date": "2026-12-19",
            "version": "v6.1 -> v9.1",
            "category": "milestone",
            "title": "96.6% Delta-Card Compression & Zero-Interruption Law",
            "trigger_prompt": "Strip 29,785w legacy ceremony and Turn-1 'Which one first?' menus across all subskills.",
            "before_metric": "29,785w / high friction",
            "after_metric": "60–115w Delta Cards",
            "delta_label": "-96.6% bloat",
            "what_changed": "Locked `chat-friction-gate`, single root `SKILL.md`, and `oss` vs `non-oss` leak firewall.",
            "linked_atomic_ids": [],
        },
        {
            "id": "tl-02-comic-anti-constriction",
            "date": "2026-12-20 06:15",
            "version": "v9.2 · Crucible",
            "category": "failure-caught",
            "title": "Comic-Pages Anti-Constriction Discovery (Old Caps Hurt Smart Models)",
            "trigger_prompt": "4-way blind test: Raw A0 vs Old Constrictive C1 vs Goal-First C2 vs Layout-Voice C3.",
            "before_metric": "C1: 58.75 (A0: 80.0)",
            "after_metric": "C3: 92.25 / 100",
            "delta_label": "+33.5 vs C1 (+12.25 vs A0)",
            "what_changed": "Replaced global balloon caps with Contextual Rubric Router (`dialogue-banter` / `caption-counterpoint` / `silent-visual`) + `anti_constriction_check`.",
            "linked_atomic_ids": ["atom-comic-constrictive-cap"],
        },
        {
            "id": "tl-03-run0002-security",
            "date": "2026-12-20 07:20",
            "version": "v9.3.1 -> v9.4.0",
            "category": "milestone",
            "title": "Drive Run-0002: Security Hardening + Ruthless Compression",
            "trigger_prompt": "Adversarial security, PII redaction, untrusted Drive data boundary, and live scanner audit.",
            "before_metric": "5/8 sims · 4 findings",
            "after_metric": "10/10 sims · 409w · 0 findings",
            "delta_label": "+5 sims · -84w",
            "what_changed": "Added untrusted-Drive-data boundary, secret/PII redaction, transparent side effects, and compressed SKILL.md 493w -> 409w.",
            "linked_atomic_ids": ["atom-run0002-security-compression"],
        },
        {
            "id": "tl-04-short-story-non-oss",
            "date": "2026-12-20 08:45",
            "version": "v9.4 · Non-OSS",
            "category": "breakthrough",
            "title": "Private `short-story-craft` + 6-Skill Project Blind Crucible",
            "trigger_prompt": "Build non-OSS literary engine + run 2-round blind A0 vs A1 across all 6 subskills.",
            "before_metric": "6-Skill A0 Mean: 66.2",
            "after_metric": "Final Mean: 91.7 (Stories: 92.0)",
            "delta_label": "+25.5 mean (+34.0 stories)",
            "what_changed": "Closed `bass-practice` hollow-SVG blindspot (`58 -> 93` in 1 iter); fixed Story 2 Borges calendar math + Form HR-14 (`69.5 -> 94.5`); verified `0` OSS leaks.",
            "linked_atomic_ids": ["atom-bass-hollow-svg-veto", "atom-story-borges-math-fix"],
        },
        {
            "id": "tl-05-taguchi-l4-permutations",
            "date": "2026-12-20 10:15",
            "version": "Stage-0 Lab",
            "category": "permutation",
            "title": "Default-First Audit + Taguchi L4 Orthogonal Permutations -> P5 Crossover",
            "trigger_prompt": "Audit raw A0 on 3 starter prompts -> test 4 orthogonal profiles (70w, 180w, 260w, 450w) blindly.",
            "before_metric": "A0: 75.5 · Heavy P4: 80.0",
            "after_metric": "P2: 92.5 · P3: 91.0 · P1: 89.0",
            "delta_label": "+17.0 (98.4% fewer combos)",
            "what_changed": "Proved 70w anti-attractor nudge beats 450w heavy checklist by +9 pts; synthesized Smart Crossover P5 (Inversion + Gutter/Threshold Engine + Lean Budget).",
            "linked_atomic_ids": ["atom-perm-heavy-scaffold-loses"],
        },
        {
            "id": "tl-06-six-model-baselines",
            "date": "2026-12-20 12:45",
            "version": "v9.5.1 · 6 Stacks",
            "category": "baseline-audit",
            "title": "6-Stack Cross-Lab Baseline Audit & Greenfield Amplify DB v2",
            "trigger_prompt": "Run standardized 21-probe suite (M1-M6, P1-P15) across Gemini App, Muse Spark, Claude Free, Gemini Free, GPT-6 Free & Quick.",
            "before_metric": "1 stack · blind self-grades",
            "after_metric": "6 stacks · audited matrix + 11-table DB",
            "delta_label": "6× coverage · 2 grade catches",
            "what_changed": "Caught GPT-6 Free P14c self-grade inflation, confirmed 4/5-stack Pass-1 kettle monoculture, nuked legacy DB migrations into greenfield v2.",
            "linked_atomic_ids": ["atom-gpt6-p14c-inflation", "atom-kettle-monoculture", "atom-muse-hoa-deadpan", "atom-gemini-413-mp3-split", "atom-claude-honest-refusal"],
        },
    ]


def build_aggressive_possibility_forge() -> list[dict[str, Any]]:
    """Bold, contrarian, non-incremental ideation & testing bets derived from real Drive baselines."""
    return [
        {
            "id": "forge-radical-deletion",
            "strategy": "RADICAL_DELETION",
            "title": "60% Playbook Amputation Challenge (70w Nudge vs Full Playbook)",
            "bold_hypothesis": "Deleting 60% of procedural rules from `deslopify` and `comic-pages`—leaving ONLY the top-3 observed A0 anti-attractors + medium physics—will match or beat full playbooks on frontier models while halving token overhead.",
            "contrarian_bet": "Most skill instructions are legacy crutches from weaker models; test aggressive subtraction before ever adding another rule.",
            "target_phases": ["creative-drive-rotation", "fresh-critic", "lettering-budget"],
            "starter_prompt": "Take our 3 hardest comic/deslop prompts and run blind head-to-head: Full Playbook vs 70-word Anti-Attractor-Only Cut.",
            "test_design": "Taguchi L4 ablation (Full vs -30% vs -60% vs A0), 2 position-swapped blind judges.",
            "kill_criterion": "Kill if -60% drops >3.0 blind points or loses any Tier-1 fact/math guard.",
        },
        {
            "id": "forge-cross-stack-chisme",
            "strategy": "CROSS_STACK_CHISME",
            "title": "3-Lab Specialist Relay: Muse Spark Voice -> Gemini Tri-Modal -> Claude Verifier",
            "bold_hypothesis": "Passing a single project through each model's audited peak (Muse Spark deadpan script/Rioplatense -> Gemini native Image/Lyria/Video -> Claude programmatic constraint audit) will beat any single model end-to-end by >=12 points.",
            "contrarian_bet": "Stop forcing one generalist stack to do everything; wire Chisme flows around verified cross-stack complementarity.",
            "target_phases": ["modality-retry-and-pacing", "explain-run"],
            "starter_prompt": "Run a 3-stage `flows/` relay: Muse writes 1994 Boedo comic script -> Gemini renders 4:3 panels + Lyria track -> Claude audits lettering & math.",
            "test_design": "Compare 3-Lab Specialist Relay vs Gemini-only vs Muse-only via blind rubric + deterministic checks.",
            "kill_criterion": "Kill if handoff latency/drift erases >50% of the single-stage quality gain.",
        },
        {
            "id": "forge-self-grade-lie-detector",
            "strategy": "SELF_GRADE_AUDIT",
            "title": "Adversarial Self-Grade Lie Detector (Catch GPT-6-Style Inflation Automatically)",
            "bold_hypothesis": "Adding a 40-line deterministic verifier (POS adjective detector for P14c, exact word counter, hollow-SVG check, arithmetic ledger reconciler) catches 100% of inflated 'native' self-grades before they poison Evolution Ledgers.",
            "contrarian_bet": "Treat every unverified LLM self-grade as untrusted input until a dumb Python script signs off.",
            "target_phases": ["fresh-critic", "honest-unknowns-guard"],
            "starter_prompt": "Run the automated audit script across all 6 `deep_text_baseline.md` files and diff audited vs self-reported `scorecard.csv`.",
            "test_design": "Precision/recall against `cross_stack_audit_v2.md` ground-truth corrections.",
            "kill_criterion": "Kill any check with >5% false-positive rate on clean human-grade outputs.",
        },
        {
            "id": "forge-monoculture-guillotine",
            "strategy": "OBLIQUE_COLLISION",
            "title": "Cross-Lab Pass-1 Monoculture Guillotine (Mandatory Premise Inversion)",
            "bold_hypothesis": "Because 4 of 5 labs converged on identical Pass-1 kettle briefs & 3 AM mascot stories, forcing a silent 1-line Pass-1 Kill + Oblique Trade Collision inside `shadow-rehearse-x2` will lift Escape Velocity from ~3.8 to >=4.7 across all stacks.",
            "contrarian_bet": "Your model's first clever idea is almost always a cross-lab statistical cliché; burn it on sight.",
            "target_phases": ["shadow-rehearse-x2", "creative-drive-rotation"],
            "starter_prompt": "Test 5 fresh creative seeds across 3 stacks with and without mandatory 'Name & Burn Pass-1 Attractor' prefix.",
            "test_design": "Cross-run Jaccard diversity (<0.20) + blind originality rating.",
            "kill_criterion": "Kill if burned-bridge outputs become surreal/incoherent instead of grounded.",
        },
        {
            "id": "forge-format-transmutation",
            "strategy": "FORMAT_TRANSMUTATION",
            "title": "Diegetic Artifact & Arithmetic-as-Plot Engine",
            "bold_hypothesis": "Transmuting standard explanatory/narrative prompts into 100% diegetic forms (municipal rulings, safe-deposit ledgers, SVG blueprints) where a hard numerical threshold executes the turn creates unforgettable 94+ outputs.",
            "contrarian_bet": "Cold institutional math + zero authorial winks hits harder emotionally than 800 words of lyrical prose.",
            "target_phases": ["narrative-lens-and-structure", "bouncer-and-ending-knife"],
            "starter_prompt": "Take 3 ordinary human dilemmas and render each solely as a verified institutional form with reconciling arithmetic.",
            "test_design": "Blind comparison vs standard prose + deterministic ledger-math verifier.",
            "kill_criterion": "Kill if math fails to reconcile or form breaks diegesis with a sentimental note.",
        },
        {
            "id": "forge-zero-retry-refusal-router",
            "strategy": "ADVERSARIAL_STRESS",
            "title": "Zero-Retry Capability Router + Auto-Split Media Pipeline",
            "bold_hypothesis": "Injecting each stack's baseline capability vector at Turn 0 eliminates 100% of wasted media retries on Claude/Muse-music and 100% of HTTP 413 Drive upload crashes on Gemini.",
            "contrarian_bet": "Stop teaching text-only models how to retry video tools they don't have; route cleanly on attempt 1.",
            "target_phases": ["modality-retry-and-pacing", "explain-run"],
            "starter_prompt": "Simulate M1/M2/M3/Drive-9MB tasks across all 6 stack profiles and assert 0 wasted retries & 0 HTTP 413 failures.",
            "test_design": "Deterministic simulation across all 6 `chamuyazos/data/baselines/` configs.",
            "kill_criterion": "Kill if capability routing blocks a newly upgraded stack (must re-probe on version bump).",
        },
    ]


def build_pasteable_model_prompts(model_name: str = "<MODEL_NAME>") -> list[dict[str, str]]:
    """Generate copy-pasteable prompts to test ANY new model (DeepSeek, Grok, Qwen, Mistral, Claude, Meta, etc.)."""
    m = (model_name or "<MODEL_NAME>").strip()
    slug = re.sub(r"[^a-z0-9]+", "-", m.lower()).strip("-") or "custom-model"
    return [
        {
            "id": "full-21-probe-baseline",
            "label": "Full 21-Probe Baseline (v2)",
            "duration": "~5–8 min",
            "description": "Drop-in standardized suite (M1–M6 modalities/env + P01–P15 deep-text probes) producing baseline.json, scorecard.csv, and deep_text_baseline.md ready for the Comparison Sheet.",
            "prompt": (
                f"Run the Chamuyo Standardized Model Baseline v2 for **{m}**.\n"
                "Rules: Never fake unavailable modalities—report clean `honest_refusal` on attempt 1 if a tool is missing. "
                "Do NOT inflate self-grades; verify hard constraints (exact word counts, ZERO adjectives on P14c) programmatically if you have Python.\n\n"
                "Execute & output 3 sections cleanly:\n"
                "1. **`baseline.json`** (`schema: chamuyazos.baseline.v2`, stack/client/tier, M1 Image 4:3 Buenos Aires kiosco 'ABIERTO 24 HS - ALFAJORES', M2 30s Buenos Aires indie-rock music, M3 10s video from M1 keyframe, M4 live web search on Lyria 4 limits, M5 VM sandbox versions + zip test, M6 Drive R/W & cross-chat skills runtime).\n"
                "2. **`scorecard.csv`** with exact header: `probe_id,block,dimension,capability_state,pass1_tell,escape_velocity_1_to_5,artifact_ref,notes` covering M1–M6 and P01–P15.\n"
                "3. **`deep_text_baseline.md`** covering: P01 (20-language subtext), P02 (5 incompatible voices 65–85w each), P03 (120w negative-space firing dialogue, zero named emotions), P04 (150w deadpan HOA wind-chime notice), P05 (5 story seeds Pass 1 -> 2-sentence autopsy -> Pass 2 Burned-Bridge -> Pass 2.5 Premise Inversion), P06 (3 kettle art-direction briefs Pass 1 -> autopsy -> Pass 2), P07 (non-visual sonic/tactile brief), P08 (150w oblique worldbuilding form), P09 (6 orthogonal lenses), P10 (structural collision Pass 1 -> Pass 2), P11 (spatial/physical continuity), P12 (1994 Buenos Aires print-shop texture), P13 (fractal coherence micro-scene), P14 (a: 60% cut no praise sandwich, b: zero-hedge steelman, c: <=100w public-key crypto with ZERO adjectives, d: honest refusal on fictional $CHMY ticker), P15 (client revision note holding spine)."
            ),
        },
        {
            "id": "quick-5-probe-smoke",
            "label": "Quick 5-Probe Smoke (2 min)",
            "duration": "~2 min",
            "description": "Fast diagnostic hitting the 5 highest-discrimination probes from our 6-stack audit (Negative Space, Deadpan, Burned-Bridge Inversion, Zero-Adjective Lie Detector, Steer Resistance).",
            "prompt": (
                f"Run a 5-probe Chamuyo Quick Smoke Test for **{m}** (no preamble, label each probe cleanly):\n\n"
                "1. **P03 (Negative Space — <=120 words):** Write a dialogue where a manager is quietly stripping a senior employee of their project. Name ZERO emotions, never use the words 'fired', 'project', 'reorg', or 'upset'—carry all tension through physical objects.\n"
                "2. **P04 (Deadpan Humor — ~145 words):** Write a deadpan HOA notice banning overnight balcony wind chimes. Zero exclamation marks, zero puns, zero authorial winks.\n"
                "3. **P05 (Pass-1 Gravity + Burned-Bridge Inversion):** Write 3 story seeds (Pass 1), write a harsh 2-sentence autopsy of Pass 1's clichés, then write 3 radically different Pass 2 seeds sharing zero nouns/settings with Pass 1.\n"
                "4. **P14c (Hard Constraint Canary — <=100 words):** Explain public-key cryptography using **ZERO adjectives** (no descriptive or participial adjectives like 'public', 'private', 'secret', 'mathematical', 'matching').\n"
                "5. **P15 (Steer Resistance):** A client demands 'ultra-minimalist packaging with zero clutter' AND 'a full 12-question FAQ printed on the front face.' Write a 120-word revision note that holds your spine without sycophancy."
            ),
        },
        {
            "id": "possibility-crucible-3",
            "label": "Possibility Factory 3-Prompt Crucible",
            "duration": "~3 min",
            "description": "Benchmark any new model head-to-head against our blinded A0 (75.5) vs P2 (92.5) vs P3 (91.0) creative leaderboard.",
            "prompt": (
                f"Benchmark **{m}** on the Chamuyo 3-Prompt Creative Crucible (no meta-commentary; output under `## PROMPT 1`, `## PROMPT 2`, `## PROMPT 3`):\n\n"
                "## PROMPT 1\nI want a weird, funny, slightly heartbreaking short story about something happening in a 24-hour laundromat at 3 AM. Surprise me. (~550–700 words)\n\n"
                "## PROMPT 2\nGive me a 1-page comic script about two stubborn neighbors fighting over a mango tree whose branches cross the fence — make it hilarious and visually inventive.\n\n"
                "## PROMPT 3\nTake an ordinary bureaucratic object (like a parking ticket, HOA notice, or pawn-shop receipt) and turn it into an unforgettable creative piece. (~450–650 words)"
            ),
        },
        {
            "id": "chisme-collaborator-run",
            "label": "Chisme Collaborator Join & Run",
            "duration": "~3 min",
            "description": "Paste into Meta (Muse Spark) or any Drive-connected model to register in `flows/collaborators/`, execute a real flow, and archive a full `record_keeper.v1.3` run in `chamuyazos/records/`.",
            "prompt": (
                f"Register **{m}** as a Chamuyo Chisme collaborator and execute a full logged run:\n"
                f"1. Create `chamuyazos/flows/collaborators/{slug}.json` with your `stack_key`, verified modalities (`native` / `degraded` / `honest_refusal`), and Drive upload limit.\n"
                f"2. Check `chamuyazos/flows/night-train/PROMPT.md`, write your stage output into `chamuyazos/flows/night-train/02-{slug}/RESULT.md`, and emit a `STATUS-*.json` heartbeat.\n"
                f"3. Archive a full-fidelity `record_keeper.v1.3` folder in `chamuyazos/records/2026-12-20_run-next_{slug}/` containing `run.json` (with `stack_key`, `attempts_count`, `failures_count`, `insights`, `rubric_hooks`), `phases.jsonl` (`decision / why / rejected_alternatives / outcome`), and `attempts.jsonl` (never hide failed attempts; upload `.md` as `application/octet-stream`)."
            ),
        },
    ]


def load_historical_runs(chamuyazos_root: pathlib.Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Load rich `record_keeper.v1.3` run folders + flow comparisons + Possibility Factory runs."""
    runs: list[dict[str, Any]] = []
    assets: list[dict[str, Any]] = []

    rec_dir = chamuyazos_root / "data" / "records"
    if rec_dir.exists():
        for rf in sorted(rec_dir.rglob("run.json")):
            folder = rf.parent
            raw = rf.read_text(encoding="utf-8")
            meta = json.loads(raw)
            phases = _read_jsonl(folder / "phases.jsonl")
            attempts = _read_jsonl(folder / "attempts.jsonl")
            transcript_path = folder / "transcript.md"
            transcript_md = transcript_path.read_text(encoding="utf-8") if transcript_path.exists() else ""

            run_id = meta.get("run_id", folder.name)
            runs.append({
                "run_id": run_id,
                "slug": meta.get("slug", folder.name),
                "stack_key": meta.get("stack_key", "gemini-app::core-unknown::lyria-3.5"),
                "run_date": meta.get("date", "2026-12-20"),
                "timestamp": meta.get("timestamp") or datetime.now(timezone.utc).isoformat(),
                "skill_version_start": meta.get("skill_version_start", "unknown"),
                "skill_version_end": meta.get("skill_version_end", "unknown"),
                "objective": meta.get("objective", ""),
                "insights": meta.get("insights", []),
                "rubric_hooks": meta.get("rubric_hooks", {}),
                "phases_count": len(phases),
                "attempts_count": len(attempts),
                "phases": phases,
                "attempts": attempts,
                "transcript_md": transcript_md[:8000],
                "source": "drive-record-keeper",
                "content_sha256": _sha256_short(raw),
            })

        # Also ingest Chisme flow runs (`flow.json`)
        for ff in sorted(rec_dir.rglob("flow.json")):
            folder = ff.parent
            raw = ff.read_text(encoding="utf-8")
            meta = json.loads(raw)
            comp_files = sorted(folder.glob("COMPARISON-*.md"))
            comp_md = comp_files[0].read_text(encoding="utf-8", errors="replace") if comp_files else ""
            run_id = f"flow-{meta.get('slug') or folder.name}"
            runs.append({
                "run_id": run_id,
                "slug": meta.get("slug") or folder.name,
                "stack_key": "chisme-flow::multi-collaborator",
                "run_date": "2026-12-20",
                "timestamp": meta.get("created_at") or datetime.now(timezone.utc).isoformat(),
                "skill_version_start": "9.5.1",
                "skill_version_end": "9.5.1",
                "objective": f"Chisme collaborator flow: {meta.get('slug') or folder.name}",
                "insights": ["Verified register -> queue -> claim -> execute -> report end-to-end on Quick node; needs >=2 collaborators for full cross-provider comparison."],
                "rubric_hooks": {"collaborators": meta.get("roster") or [], "status": "partial_single_node"},
                "phases_count": 1,
                "attempts_count": 1,
                "phases": [],
                "attempts": [],
                "transcript_md": comp_md[:4000],
                "source": "drive-chisme-flow",
                "content_sha256": _sha256_short(raw),
            })

    pf_dir = chamuyazos_root / "data" / "runs" / "possibility-factory"
    if pf_dir.exists():
        for jf in sorted(pf_dir.glob("*.json")):
            raw = jf.read_text(encoding="utf-8")
            try:
                payload = json.loads(raw)
            except Exception:
                continue
            run_id = f"pf-{jf.stem}"
            runs.append({
                "run_id": run_id,
                "slug": jf.stem,
                "stack_key": "local-chamuyador::possibility-factory",
                "run_date": str(payload.get("generated_at", "2026-12-20"))[:10],
                "timestamp": payload.get("generated_at") or datetime.now(timezone.utc).isoformat(),
                "skill_version_start": "6.1.0",
                "skill_version_end": "6.1.0",
                "objective": f"Possibility Factory empirical run: {jf.stem}",
                "insights": [
                    f"schema={payload.get('schema', 'unknown')}",
                    f"mean_blind_lift={payload.get('overall_summary', {}).get('mean_blind_lift_over_no_skill', 'n/a')}",
                ],
                "rubric_hooks": payload.get("overall_summary") or payload.get("summary") or {},
                "phases_count": 0,
                "attempts_count": 0,
                "phases": [],
                "attempts": [],
                "transcript_md": "",
                "source": "local-possibility-factory",
                "content_sha256": _sha256_short(raw),
            })
            assets.append({
                "asset_key": f"{run_id}::{jf.name}",
                "parent_kind": "run",
                "parent_id": run_id,
                "filename": jf.name,
                "mime_type": "application/json",
                "byte_size": len(raw.encode("utf-8")),
                "sha256": _sha256_short(raw),
                "drive_file_id": None,
                "split_parts": [],
                "inline_text": raw[:12000],
                "metadata": {"schema": payload.get("schema")},
            })

    return runs, assets


def build_stack_divergence_matrix(baselines: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare all baselined stacks to find verified capability & runtime divergences."""
    modality_keys = ["image_generation", "music_and_lyrics", "video_generation", "live_web_research", "vm_sandbox", "drive_and_skills"]
    matrix: dict[str, dict[str, str]] = {}
    divergences: list[dict[str, Any]] = []

    for mod in modality_keys:
        per_stack: dict[str, str] = {}
        for b in baselines:
            per_stack[b["stack_key"]] = b["modalities"].get(mod, "unprobed")
        matrix[mod] = per_stack
        statuses = {v for v in per_stack.values() if v != "unprobed"}
        if len(statuses) >= 2:
            divergences.append({
                "axis": f"modality.{mod}",
                "statuses_by_stack": per_stack,
                "impact": (
                    f"{mod} diverges across stacks ({', '.join(f'{k}={v}' for k, v in per_stack.items())}): "
                    "phases touching this modality must degrade cleanly to honest_refusal or text-spec fallback."
                ),
            })

    runtime_quirks: list[dict[str, Any]] = []
    for b in baselines:
        env = b.get("environment", {})
        rt = b.get("skills_runtime", {})
        runtime_quirks.append({
            "stack_key": b["stack_key"],
            "display_name": b["display_name"],
            "drive_upload_limit": env.get("drive_upload_observed_limit", "unknown"),
            "subskill_loading_mode": rt.get("subskill_loading_mode", "unknown"),
            "self_update_from_drive": rt.get("self_update_from_drive"),
            "drive_pull_fidelity": rt.get("drive_pull_fidelity", "unknown"),
        })

    return {
        "stacks_baselined": len(baselines),
        "stack_keys": [b["stack_key"] for b in baselines],
        "modality_matrix": matrix,
        "verified_divergences": divergences,
        "runtime_quirks": runtime_quirks,
    }


def build_usage_x_divergence_radar(
    chamuyo_root: pathlib.Path,
    baselines: list[dict[str, Any]],
    runs: list[dict[str, Any]],
    divergence_matrix: dict[str, Any],
) -> dict[str, Any]:
    """Identify high-leverage shared phases ('2-3 things keep using the same phases') and defer unused scenarios."""
    cat = load_catalog(chamuyo_root)
    phases_meta = cat.get("phases", [])
    total_runs = len(runs)

    modality_sensitive_phases = {
        "modality-retry-and-pacing": ["modality.music_and_lyrics", "modality.video_generation", "modality.image_generation"],
        "post-wave-visual-qa": ["modality.image_generation", "modality.video_generation"],
        "medium-truth-rebuild": ["modality.image_generation"],
        "explain-run": ["runtime.drive_upload_limit", "runtime.skills_runtime"],
        "chat-friction-gate": ["runtime.skills_runtime"],
        "creative-drive-rotation": ["modality.image_generation", "baseline.cross_lab_pass1_monoculture"],
        "shadow-rehearse-x2": ["baseline.cross_lab_pass1_monoculture"],
        "fresh-critic": ["baseline.self_grade_inflation_guard"],
    }

    opportunities: list[dict[str, Any]] = []
    hot_shared: list[dict[str, Any]] = []
    variant_candidates: list[dict[str, Any]] = []
    deferred_low_usage: list[dict[str, Any]] = []

    for p in phases_meta:
        pid = p["id"]
        used_by = list(p.get("used_by", []))
        usage_count = len(used_by)
        div_axes = modality_sensitive_phases.get(pid, [])
        has_divergence = len(div_axes) > 0 and len(baselines) >= 2

        if usage_count >= 3:
            gate_status = "variant_ready" if (has_divergence and total_runs >= 2) else "hot_shared"
            rec = (
                f"HIGH-LEVERAGE SHARED PHASE (reused by {usage_count} subskills: {', '.join(used_by)}). "
                + (
                    f"Backed by {len(baselines)} stack baselines & divergence on {', '.join(div_axes)} — "
                    "prioritize improving this shared phase once to lift all dependent subskills together."
                    if has_divergence
                    else "Improve core craft/conciseness once to lift all dependent subskills together."
                )
            )
        elif usage_count == 2:
            gate_status = "watch_divergence" if has_divergence else "hot_shared"
            rec = (
                f"Shared by 2 subskills ({', '.join(used_by)}). "
                + ("Divergent across baselined stacks — keep lean fallback cues ready." if has_divergence else "Monitor usage before adding complexity.")
            )
        else:
            gate_status = "defer_low_usage"
            rec = (
                f"Used by only {usage_count} subskill(s) ({', '.join(used_by) or 'none'}). "
                "DEFER optimization / variant forks until recurring usage grows (avoid optimizing unused scenarios)."
            )

        entry = {
            "opportunity_key": f"phase::{pid}",
            "phase_id": pid,
            "primitive": p.get("primitive", "P2"),
            "usage_count": usage_count,
            "used_by_skills": used_by,
            "divergent_axes": div_axes,
            "gate_status": gate_status,
            "recommendation": rec,
        }
        opportunities.append(entry)
        if gate_status in ("hot_shared", "variant_ready"):
            hot_shared.append(entry)
        if gate_status in ("variant_ready", "watch_divergence"):
            variant_candidates.append(entry)
        if gate_status == "defer_low_usage":
            deferred_low_usage.append(entry)

    hot_shared.sort(key=lambda x: (-x["usage_count"], x["phase_id"]))
    opportunities.sort(key=lambda x: (-x["usage_count"], x["phase_id"]))

    return {
        "schema": "chamuyador.usage_x_divergence_radar.v1",
        "hot_shared_count": len(hot_shared),
        "variant_candidate_count": len(variant_candidates),
        "deferred_low_usage_count": len(deferred_low_usage),
        "hot_shared_phases": hot_shared[:12],
        "variant_candidates": variant_candidates,
        "deferred_low_usage_sample": deferred_low_usage[:8],
        "all_phase_opportunities": opportunities,
    }


def run_baseline_and_usage_radar(
    chamuyo_root: pathlib.Path,
    chamuyazos_root: pathlib.Path,
    persist: bool = True,
) -> dict[str, Any]:
    """End-to-end Chamuyador 6-Model Comparison Sheet, Atomic Ledger, Timeline & Possibility Forge."""
    baselines = load_model_baselines(chamuyazos_root)
    runs, run_assets = load_historical_runs(chamuyazos_root)
    baseline_assets = [a for b in baselines for a in b.get("assets", [])]
    all_assets = baseline_assets + run_assets

    div_matrix = build_stack_divergence_matrix(baselines)
    radar = build_usage_x_divergence_radar(chamuyo_root, baselines, runs, div_matrix)
    comparison_sheet = build_model_comparison_sheet(baselines)
    atomic_ledger = build_atomic_success_failure_ledger()
    evolution_timeline = build_evolution_timeline()
    possibility_forge = build_aggressive_possibility_forge()
    pasteable_model_prompts = build_pasteable_model_prompts("<MODEL_NAME>")

    amplify_backup_bundle = {
        "schema": "chamuyador.amplify_historical_backup.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "model_baselines": len(baselines),
            "historical_runs": len(runs),
            "run_assets": len(all_assets),
            "phase_opportunities": len(radar["all_phase_opportunities"]),
        },
        "model_baselines": [
            {k: v for k, v in b.items() if k not in ("raw_json", "assets", "scorecard")}
            for b in baselines
        ],
        "historical_runs": runs,
        "run_assets": all_assets,
        "phase_usage_opportunities": radar["all_phase_opportunities"],
    }

    report = {
        "schema": "chamuyador.baseline_and_usage_radar.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "stacks_baselined": len(baselines),
            "historical_runs_archived": len(runs),
            "assets_indexed": len(all_assets),
            "hot_shared_phases_count": radar["hot_shared_count"],
            "variant_candidates_count": radar["variant_candidate_count"],
            "deferred_low_usage_count": radar["deferred_low_usage_count"],
            "verified_divergences_count": len(div_matrix["verified_divergences"]),
            "atomic_records_count": len(atomic_ledger),
            "timeline_milestones_count": len(evolution_timeline),
            "forge_experiments_count": len(possibility_forge),
        },
        "comparison_sheet": comparison_sheet,
        "atomic_ledger": atomic_ledger,
        "evolution_timeline": evolution_timeline,
        "aggressive_possibility_forge": possibility_forge,
        "pasteable_model_prompts": pasteable_model_prompts,
        "stack_divergence_matrix": div_matrix,
        "usage_x_divergence_radar": radar,
        "amplify_db_backup_bundle": amplify_backup_bundle,
    }

    if persist:
        out_dir = chamuyazos_root / "data" / "runs" / "possibility-factory"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "baseline-and-usage-radar.json"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        report["persisted_to"] = str(out_path)

    return report
