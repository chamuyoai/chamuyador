"""Tests for OSS vs. non-OSS visibility tagging, leak-proof public/chamuyo/ export, thin shell, and zero-server local_check.py."""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import zipfile

from chamuyador.catalog import load_catalog
from chamuyador.checks import check_layers, lint_chamuyo
from chamuyador.vault_sync import export_sync_head

REPO = pathlib.Path(__file__).resolve().parents[3]
CHAMUYO = REPO / "chamuyo"
PUBLIC_CHAMUYO = REPO / "public" / "chamuyo"
EXPECTED_OSS = {"deslopify", "comic-pages", "story-sparks", "bass-practice", "regional-es-en"}
EXPECTED_NON_OSS = {"short-story-craft"}


def test_exact_oss_and_non_oss_visibility_split() -> None:
    cat = load_catalog(CHAMUYO)
    oss = {s["name"] for s in cat["skills"] if s.get("visibility") == "oss"}
    non_oss = {s["name"] for s in cat["skills"] if s.get("visibility") == "non-oss"}
    assert oss == EXPECTED_OSS
    assert non_oss == EXPECTED_NON_OSS
    assert len(oss | non_oss) == 6
    lint = lint_chamuyo(CHAMUYO)
    assert lint["ok"] is True
    assert lint["visibility_counts"] == {"oss": 5, "non-oss": 1}


def test_standalone_local_check_and_thin_shell(tmp_path: pathlib.Path) -> None:
    proc = subprocess.run(
        [sys.executable, str(CHAMUYO / "scripts" / "local_check.py"), "--json", "--runtime-target", "compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    assert data["ok"] is True
    assert data["skill_md_count"] == 1
    assert data["visibility_counts"] == {"oss": 5, "non-oss": 1}
    assert data["bass_tab_check"]["ok"] is True
    assert data["routing_smoke"]["accuracy"] == 1.0
    assert "runtime-tier.compact-local" in data["conditional_phases_used"]

    thin_dir = tmp_path / "thin"
    thin_zip = tmp_path / "chamuyo-thin-shell.zip"
    subprocess.run(
        [sys.executable, str(CHAMUYO / "scripts" / "local_check.py"), "--build-thin-shell", str(thin_dir), "--zip", str(thin_zip)],
        capture_output=True,
        text=True,
        check=True,
    )
    with zipfile.ZipFile(thin_zip) as zf:
        assert sorted(zf.namelist()) == ["chamuyo/ROUTING-INDEX.json", "chamuyo/SKILL.md"]


def test_public_oss_export_has_zero_private_leaks_and_single_skill_md(tmp_path: pathlib.Path) -> None:
    cat = load_catalog(CHAMUYO)
    non_oss = sorted(s["name"] for s in cat["skills"] if s.get("visibility") != "oss")
    assert non_oss == sorted(EXPECTED_NON_OSS)

    out_dir = tmp_path / "public-chamuyo"
    out_zip = tmp_path / "chamuyo-oss-starter.zip"
    proc = subprocess.run(
        [sys.executable, str(CHAMUYO / "scripts" / "local_check.py"), "--export-oss", str(out_dir), "--zip", str(out_zip)],
        capture_output=True,
        text=True,
        check=True,
    )
    res = json.loads(proc.stdout)
    assert res["ok"] is True
    assert set(res["oss_subskills"]) == EXPECTED_OSS
    assert res["leak_count"] == 0

    # Confirm strictly 1 root SKILL.md and clean Layer Firewall on exported OSS pack
    assert [str(p.relative_to(out_dir)) for p in out_dir.rglob("SKILL.md")] == ["SKILL.md"]
    assert sorted(d.name for d in (out_dir / "subskills").iterdir() if d.is_dir()) == sorted(EXPECTED_OSS)
    assert check_layers(out_dir)["ok"] is True

    # Confirm zero non-oss names leak in directory OR zip
    with zipfile.ZipFile(out_zip) as zf:
        for member in zf.namelist():
            text = zf.read(member).decode("utf-8", errors="replace")
            for priv in non_oss:
                assert not re.search(rf"\b{re.escape(priv)}\b", text), f"Zip member {member} leaked {priv}"

    # Verify committed public/chamuyo/ AND public site/downloads/ contain ZERO non-oss leaks
    assert PUBLIC_CHAMUYO.exists()
    assert sorted(d.name for d in (PUBLIC_CHAMUYO / "subskills").iterdir() if d.is_dir()) == sorted(EXPECTED_OSS)
    site_dl = REPO / "site" / "downloads"
    for dl in sorted(site_dl.glob("*")):
        if dl.suffix == ".zip":
            with zipfile.ZipFile(dl) as zf:
                for member in zf.namelist():
                    txt = zf.read(member).decode("utf-8", errors="replace")
                    for priv in non_oss:
                        assert not re.search(rf"\b{re.escape(priv)}\b", txt), f"site/downloads/{dl.name}:{member} leaked {priv}"
        elif dl.is_file():
            txt = dl.read_text(encoding="utf-8", errors="replace")
            for priv in non_oss:
                assert not re.search(rf"\b{re.escape(priv)}\b", txt), f"site/downloads/{dl.name} leaked {priv}"


def test_sync_head_includes_visibility_and_phase_variants() -> None:
    bundle = export_sync_head(CHAMUYO)
    oss_entries = [s for s in bundle["skills"] if s.get("visibility") == "oss"]
    assert len(oss_entries) == 5
    variant_paths = [a["repo_path"] for a in bundle["assets"] if a.get("kind") == "phase_variant"]
    assert "chamuyo/shared/phases/variants/runtime-tier.compact-local.md" in variant_paths
    assert "chamuyo/shared/phases/variants/runtime-tier.full-server.md" in variant_paths
