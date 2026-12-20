"""Tests ensuring every CLI command is centralized outside Strands and Ergo analysis enforces policy."""
from __future__ import annotations

import pathlib
import re

import pytest

from chamuyador.command_registry import COMMAND_REGISTRY, list_command_names, render_commands_markdown
from chamuyador.ergo_analysis import run_ergo_analysis

CLI_PATH = pathlib.Path(__file__).resolve().parents[1] / "chamuyador" / "cli.py"
DOCS_PATH = pathlib.Path(__file__).resolve().parents[2] / "docs" / "COMMANDS.md"


def test_command_registry_covers_every_cli_subcommand():
    src = CLI_PATH.read_text(encoding="utf-8")
    cli_cmds = set(re.findall(r'add_parser\("([a-z0-9-]+)"\)', src))
    reg_cmds = set(list_command_names())
    assert cli_cmds == reg_cmds, f"CLI/registry mismatch: missing={cli_cmds - reg_cmds}, extra={reg_cmds - cli_cmds}"
    # Every command must specify clear ownership outside Strands unless explicitly flagged
    for c in COMMAND_REGISTRY:
        assert c["owner_module"].startswith("chamuyador.")
        assert isinstance(c["uses_ergo"], bool)
        assert isinstance(c["uses_strands"], bool)


def test_commands_markdown_is_current():
    assert DOCS_PATH.exists(), "Run `chamuyador.cli commands --markdown --out ../docs/COMMANDS.md`"
    assert DOCS_PATH.read_text(encoding="utf-8") == render_commands_markdown()


def test_ergo_analysis_offline_and_policy_guard(tmp_path: pathlib.Path):
    cz = tmp_path / "chamuyazos"
    res = run_ergo_analysis(cz, live_bedrock=False)
    assert res["status"] == "offline_no_ai"
    assert res["model_policy"]["model_id"] == "us.amazon.ergo-1.0"
    assert (cz / "bus" / "outbox" / "radar" / "latest-ergo-analysis.json").exists()

    with pytest.raises(ValueError, match="policy|400"):
        run_ergo_analysis(cz, live_bedrock=False, model_id="us.amazon.nova-pro-v1:0")


def test_velocity_lanes_variants_creative_drives_and_strands_scan():
    from chamuyador.velocity_and_variants import (
        build_velocity_report,
        classify_velocity_lane,
        generate_media_creative_drive,
        resolve_phase_variant,
    )

    chamuyo_root = pathlib.Path(__file__).resolve().parents[3] / "chamuyo"
    # Rich images stay in fast-aggressive lane; only full video/song production hits the barrier
    assert classify_velocity_lane("deslopify")["lane"] == "fast-aggressive"
    assert classify_velocity_lane("comic-pages")["lane"] == "fast-aggressive"
    assert classify_velocity_lane("bass-practice")["lane"] == "media-barrier"
    assert resolve_phase_variant(chamuyo_root, "creative-drive-rotation", "fast-image") == "creative-drive-rotation.fast-image.md"
    assert resolve_phase_variant(chamuyo_root, "creative-drive-rotation", "heavy-video-song") == "creative-drive-rotation.heavy-video-song.md"

    drives = [generate_media_creative_drive(g) for g in range(4)]
    assert len({d["era_geography"] for d in drives}) == 4
    assert len({d["tactile_medium"] for d in drives}) == 4

    rep = build_velocity_report(chamuyo_root)
    assert rep["fast_lane_count"] == 5
    assert rep["media_barrier_count"] == 1
    assert len(rep["phase_variants"]) >= 4
    assert rep["strands_opportunities"]["missed_count"] >= 8
