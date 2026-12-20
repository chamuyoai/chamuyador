"""Thin Download Sync & Version Restore for Chamuyo <-> Chamuyador Amplify DB."""
from __future__ import annotations

import hashlib
import json
import pathlib
from datetime import datetime, timezone
from typing import Any

from .catalog import load_catalog
from .checks import check_layers


def export_sync_head(chamuyo_root: pathlib.Path) -> dict[str, Any]:
    """Export a slim latest-head bundle (`chamuyo.sync_head.v1`) for thin local/Drive execution."""
    cat = load_catalog(chamuyo_root)
    skills = [
        {
            "repo_path": f"chamuyo/subskills/{s['name']}/PLAYBOOK.md",
            "version_tag": s["version"],
            "visibility": s.get("visibility", "non-oss"),
            "sha256": hashlib.sha256(s["skill_md"].encode("utf-8")).hexdigest(),
            "content": s["skill_md"],
        }
        for s in cat["skills"]
    ]
    phases = [
        {
            "repo_path": f"chamuyo/shared/phases/{p['id']}.md",
            "version_tag": cat["version"],
            "sha256": hashlib.sha256(p["body"].encode("utf-8")).hexdigest(),
            "content": p["body"],
        }
        for p in cat["phases"]
    ]
    assets = []
    for s in cat["skills"]:
        for k in s["kits"]:
            assets.append({"repo_path": k["repo_path"], "kind": "kit", "content": k["content"]})
        for r in s["refs"]:
            assets.append({"repo_path": r["repo_path"], "kind": r["kind"], "content": r["content"]})
        assets.append({
            "repo_path": f"chamuyo/subskills/{s['name']}/taste-matrix.json",
            "kind": "matrix",
            "content": json.dumps({
                "skill": s["name"],
                "version": s["version"],
                "category": s["category"],
                "visibility": s.get("visibility", "non-oss"),
                "knobs": s["knobs"],
            }, indent=2) + "\n",
        })
        assets.append({
            "repo_path": f"chamuyo/shared/rubrics/{s['name']}.md",
            "kind": "rubric",
            "content": s["rubric_md"],
        })
    vdir = chamuyo_root / "shared" / "phases" / "variants"
    if vdir.exists():
        for vf in sorted(vdir.glob("*.md")):
            assets.append({
                "repo_path": f"chamuyo/shared/phases/variants/{vf.name}",
                "kind": "phase_variant",
                "content": vf.read_text(encoding="utf-8"),
            })
    contracts = [
        {
            "repo_path": "chamuyo/SKILL.md",
            "version_tag": cat["version"],
            "sha256": hashlib.sha256(cat["core"]["skill_md"].encode("utf-8")).hexdigest(),
            "content": cat["core"]["skill_md"],
        },
        *[
            {
                "repo_path": c["repo_path"],
                "version_tag": cat["version"],
                "sha256": hashlib.sha256(c["content"].encode("utf-8")).hexdigest(),
                "content": c["content"],
            }
            for c in cat["contracts"]
        ],
    ]
    head_sha = hashlib.sha256(
        "|".join(sorted(x["repo_path"] for x in skills + phases + contracts + assets)).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "schema": "chamuyo.sync_head.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "version": cat["version"],
        "head_sha": head_sha,
        "skills": skills,
        "phases": phases,
        "contracts": contracts,
        "assets": assets,
    }


def apply_sync_head(bundle: dict[str, Any], target_dir: pathlib.Path) -> dict[str, Any]:
    """Apply a downloaded `chamuyo.sync_head.v1` bundle safely onto disk (confined path + layer check)."""
    if bundle.get("schema") != "chamuyo.sync_head.v1":
        raise ValueError(f"Unsupported sync schema: {bundle.get('schema')}")
    root = target_dir.resolve()
    root.mkdir(parents=True, exist_ok=True)
    written = []
    for section in ("contracts", "phases", "skills", "assets"):
        for item in bundle.get(section, []):
            rel_raw = str(item.get("repo_path", "")).strip()
            if rel_raw.startswith("chamuyo/"):
                rel_raw = rel_raw[len("chamuyo/") :]
            if not rel_raw or ".." in pathlib.PurePosixPath(rel_raw).parts or rel_raw.startswith("/"):
                raise ValueError(f"Unsafe sync path rejected: {item.get('repo_path')}")
            dest = (root / rel_raw).resolve()
            if not str(dest).startswith(str(root)):
                raise ValueError(f"Path escape rejected: {rel_raw}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(str(item.get("content", "")), encoding="utf-8")
            written.append(rel_raw)

    layer = check_layers(root)
    return {
        "ok": layer["ok"],
        "written_files": len(written),
        "head_sha": bundle.get("head_sha"),
        "layer_findings": layer["findings"],
    }


def export_google_compiled_pack(chamuyo_root: pathlib.Path, out_dir: pathlib.Path) -> dict[str, Any]:
    """Compile a Google-Agent-optimized two-tier distribution:
      1. Tiny `chamuyo-routing-index.json` (~3 KB) with per-skill triggers, visibility, and content SHA-256.
      2. Flat, uniquely named `compiled/chamuyo-card-<skill>.md` files with active phases and compact variants pre-merged.
    """
    from .checks import parse_frontmatter

    cat = load_catalog(chamuyo_root)
    phase_map = {p["id"]: p["body"] for p in cat["phases"]}

    # Load compact/local variants keyed by base_phase so we can pre-merge them cleanly
    variants_by_base: dict[str, list[tuple[str, str]]] = {}
    vdir = chamuyo_root / "shared" / "phases" / "variants"
    if vdir.exists():
        for vf in sorted(vdir.glob("*.md")):
            raw = vf.read_text(encoding="utf-8")
            vmeta, vbody = parse_frontmatter(raw)
            base = str(vmeta.get("base_phase", "")).strip()
            when = str(vmeta.get("when", "")).strip().lower()
            mode = str(vmeta.get("mode", "append")).strip().lower() or "append"
            if base and ("compact" in when or "local" in when or "fast" in when or "mobile" in when):
                variants_by_base.setdefault(base, []).append((mode, vbody.strip()))

    compiled_dir = out_dir / "compiled"
    compiled_dir.mkdir(parents=True, exist_ok=True)
    index_skills: list[dict[str, Any]] = []

    for s in cat["skills"]:
        name = s["name"]
        card_filename = f"chamuyo-card-{name}.md"
        meta, pb_body = parse_frontmatter(s["skill_md"])

        sections = [
            f"# Chamuyo Compiled Card: {name} (`v{s['version']}` · `{s.get('visibility', 'non-oss')}`)",
            "",
            pb_body.strip(),
            "",
            "## Active Silent Phases (Pre-Merged for Chat Agents)",
        ]
        for pid in s.get("phases", []):
            p_raw = phase_map.get(pid, "")
            if not p_raw:
                continue
            _, p_body = parse_frontmatter(p_raw)
            merged = p_body.strip()
            for mode, vbody in variants_by_base.get(pid, []):
                if mode == "replace":
                    merged = vbody
                else:
                    merged = f"{merged}\n\n{vbody}"
            sections.append(f"### `{pid}`\n{merged}")

        sections.append("## Default Knobs")
        sections.append("```json\n" + json.dumps(s.get("knobs", {}), indent=2) + "\n```")

        card_text = "\n\n".join(sections).strip() + "\n"
        card_sha = hashlib.sha256(card_text.encode("utf-8")).hexdigest()
        (compiled_dir / card_filename).write_text(card_text, encoding="utf-8")

        index_skills.append({
            "skill": name,
            "version": s["version"],
            "visibility": s.get("visibility", "non-oss"),
            "category": s["category"],
            "description": str(meta.get("description", "")).strip(),
            "phases": s.get("phases", []),
            "card_file": f"compiled/{card_filename}",
            "sha256": card_sha,
        })

    head_sha = hashlib.sha256(
        "|".join(f"{x['skill']}:{x['sha256']}" for x in index_skills).encode("utf-8")
    ).hexdigest()[:16]

    routing_index = {
        "schema": "chamuyo.google_routing_index.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "version": cat["version"],
        "head_sha": head_sha,
        "skills_count": len(index_skills),
        "skills": index_skills,
    }
    index_path = out_dir / "chamuyo-routing-index.json"
    index_path.write_text(json.dumps(routing_index, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "schema": routing_index["schema"],
        "head_sha": head_sha,
        "skills_compiled": len(index_skills),
        "index_path": str(index_path),
        "compiled_dir": str(compiled_dir),
    }
