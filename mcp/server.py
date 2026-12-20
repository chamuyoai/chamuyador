"""Optional zero-HTTP stdio MCP adapter exposing the Chamuyo catalog and detached mailbox."""
from __future__ import annotations

import json
import pathlib
import sys

RUNNER_DIR = pathlib.Path(__file__).resolve().parents[1] / "runner"
CHAMUYO_ROOT = pathlib.Path(__file__).resolve().parents[2] / "chamuyo"
sys.path.insert(0, str(RUNNER_DIR))

from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]

from chamuyador.catalog import load_catalog
from chamuyador.checks import lint_chamuyo
from chamuyador.detached import create_detached_spec

mcp = FastMCP("chamuyador-drive-bus")


@mcp.tool()
def list_chamuyo_skills() -> str:
    """List the 12 unified Chamuyo skills, versions, and token budgets."""
    cat = load_catalog(CHAMUYO_ROOT)
    summary = [{"name": s["name"], "category": s["category"], "version": s["version"], "tokens": s["tokens"]["total"]} for s in cat["skills"]]
    return json.dumps(summary, indent=2)


@mcp.tool()
def lint_chamuyo_pack() -> str:
    """Run layer firewall, version-skew, dead-knob, and format-guard lint on chamuyo/."""
    return json.dumps(lint_chamuyo(CHAMUYO_ROOT), indent=2)


@mcp.tool()
def queue_detached_experiment(skill: str = "comic-pages", search_strategy: str = "tpe", max_rollouts: int = 24) -> str:
    """Emit a SHA-256 signed detached experiment spec for execution on a Python Strands worker."""
    spec = create_detached_spec(skill=skill, search_strategy=search_strategy, max_rollouts=max_rollouts)
    return json.dumps(spec, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
