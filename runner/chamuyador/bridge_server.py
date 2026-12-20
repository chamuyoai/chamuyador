"""Optional local HTTP bridge letting the Amplify-hosted Chamuyador UI connect to a real Python Strands worker."""
from __future__ import annotations

import os
import pathlib
from typing import Any

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from .catalog import load_catalog
from .checks import lint_chamuyo
from .cross_model_lab import DEFAULT_CHAMUYAZOS, load_latest_live_cross_model_run, run_live_cross_model_suite
from .detached import run_detached_spec, verify_spec_digest
from .internal_agents import run_internal_inspection_and_self_optimize

CHAMUYO_ROOT = pathlib.Path(os.environ.get("CHAMUYO_ROOT", "/Users/tomaslin/dev/chamuyo/chamuyo"))
CHAMUYAZOS_ROOT = pathlib.Path(os.environ.get("CHAMUYAZOS_ROOT", str(DEFAULT_CHAMUYAZOS)))


async def health(_request: Request) -> JSONResponse:
    return JSONResponse({
        "ok": True,
        "mode": "local-bedrock-ergo-bridge",
        "ai_provider": "amazon-bedrock",
        "model_id": "us.amazon.ergo-1.0",
        "has_python_strands": True,
        "has_hydrogen_runtime": False,
        "chamuyo_read_only": True,
    })


async def get_catalog(_request: Request) -> JSONResponse:
    return JSONResponse(load_catalog(CHAMUYO_ROOT))


async def get_lint(_request: Request) -> JSONResponse:
    return JSONResponse(lint_chamuyo(CHAMUYO_ROOT))


async def run_detached(request: Request) -> JSONResponse:
    spec: dict[str, Any] = await request.json()
    if not verify_spec_digest(spec):
        return JSONResponse({"error": "Invalid or missing spec_sha256 digest"}, status_code=400)
    try:
        bundle = run_detached_spec(CHAMUYO_ROOT, spec)
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=422)
    return JSONResponse(bundle)


async def get_self_fleet(_request: Request) -> JSONResponse:
    return JSONResponse(run_internal_inspection_and_self_optimize(CHAMUYO_ROOT))


async def get_cross_model_latest(_request: Request) -> JSONResponse:
    return JSONResponse({"ok": True, "latest_live_run": load_latest_live_cross_model_run(CHAMUYAZOS_ROOT)})


async def run_cross_model_endpoint(request: Request) -> JSONResponse:
    try:
        body: dict[str, Any] = await request.json()
    except Exception:
        body = {}
    skill = str(body.get("skill") or "all").strip()
    region = str(body.get("region") or os.environ.get("CHAMUYADOR_BEDROCK_REGION") or "us-east-1").strip()
    max_tokens = int(body.get("max_tokens") or 1400)
    custom_prompt = body.get("prompt")
    if custom_prompt is not None:
        custom_prompt = str(custom_prompt).strip() or None
    live_run = run_live_cross_model_suite(
        CHAMUYO_ROOT,
        chamuyazos_root=CHAMUYAZOS_ROOT,
        skill=skill,
        region=region,
        max_tokens=max_tokens,
        custom_prompt=custom_prompt,
        persist=True,
    )
    return JSONResponse({"ok": True, "live_run": live_run})


def create_app() -> Starlette:
    origins = [o.strip() for o in os.environ.get("CHAMUYADOR_ALLOWED_ORIGINS", "http://localhost:5173,https://*.amplify.app").split(",") if o.strip()]
    app = Starlette(
        routes=[
            Route("/health", health, methods=["GET"]),
            Route("/api/catalog", get_catalog, methods=["GET"]),
            Route("/api/lint", get_lint, methods=["GET"]),
            Route("/api/self-fleet", get_self_fleet, methods=["GET"]),
            Route("/api/detached/run", run_detached, methods=["POST"]),
            Route("/api/cross-model/latest", get_cross_model_latest, methods=["GET"]),
            Route("/api/cross-model/run", run_cross_model_endpoint, methods=["POST"]),
        ]
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins if "*" not in "".join(origins) else ["*"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    return app
