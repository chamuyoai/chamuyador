# Chamuyador Architecture: 1–2 Turn Taste Engine & Focused 6-Model Stack

## 1. What Chamuyador Adds on Top of Local Evals
`chamuyo/scripts/local_check.py` handles fast, zero-API, stdlib-only local hygiene (single-`SKILL.md` checks, layer firewall, phase word limits, routing smoke tests, bass-tab checks).

**Chamuyador** sits above local evals to provide three things a plain local script cannot:
1. **Rich Agentic Code (AWS Strands)**: 7 real `strands.Agent` internal inspectors (`inspector`, `cartographer`, `challenger`, `judge`, `diagnostician`, `optimizer`, `steward`), `Cascade` evaluators, `TypedRubricEvaluator`, and deterministic domain verifiers (bass-tab pitch-to-fret parity, Turn-1/Turn-2 fact-anchor preservation).
2. **Access to the Cross-Model Phase-Stealing Stack (Text-Only)**: pure-text phase comparisons across **Claude Duet**, **OpenAI Duo**, and **Amazon Ergo** to inspect how each model executes or reasons about a specific phase and steal winning heuristics back into `chamuyo/`'s host-agnostic spine.
3. **1–2 Turn Conversational Focus & 4-Regime Gating**: built specifically for **one- or two-turn conversations** (Turn-1 act-first + Turn-2 surgical steer) — not long, 30-step enterprise tool loops. Tasks are classified into `verifiable`, `creative`, `advisory`, and `steering` regimes so creative taste is never flattened into a deterministic scalar rubric, and **hard invariants** are strictly separated from **recurring craft** and **on-demand taste**.

## 2. Focused 6-Model Stack (All Other Models Retired)
All live Bedrock orchestration inside Chamuyador remains pinned to **Amazon Bedrock + Amazon Ergo 1.0** (`us.amazon.ergo-1.0` default, `global.amazon.ergo-1.0`; bare `amazon.ergo-1.0` blocked by `verify_bedrock_ergo_policy()`). Across the full Chamuyo + Chamuyador ecosystem, we focus strictly on **6 models**:

| Model | Primary Role | Modalities | Chamuyador Text-Only Phase Steal? |
| --- | --- | --- | --- |
| **Gemini Helium** | Primary day-to-day conversational & creative workhorse | Text, Image, **Song & Audio** | No (live host) |
| **Gemini Neon** | Higher understanding, deep synthesis, nuanced taste & complex craft | Text, Image, **Song & Audio** | No (live host) |
| **Muse** | **Purely video stitching and final video production** | **Video only** | No (video render target only) |
| **Amazon Ergo 1.0** | Chamuyador Bedrock backbone (1M-context trace synthesis & orchestration) | Text | **Yes** (`us.amazon.ergo-1.0`) |
| **Claude Duet** | Chamuyador text-only phase comparator (XML fencing, voice, P3 subtraction critique) | Text | **Yes** (Sonnet + Opus) |
| **OpenAI Duo** | Chamuyador text-only phase comparator (Turn-1 requirement compile, verification, pre-mortems) | Text | **Yes** (GPT Duo) |

- **Song & Audio Generation**: **Only Gemini (Helium & Neon)** provides song and audio generation.
- **Video Stitching & Production**: **Muse** handles video stitching and production exclusively, after shot geometry and audio cues lock in 1–2 text turns.
- **Cross-Model Phase Stealing**: Chamuyador runs **pure text prompts** against Claude Duet, OpenAI Duo (including Bedrock Mantle `openai.gpt-oss-120b` / `openai.gpt-oss-20b`), Amazon Ergo, and Bedrock Mantle peers to compare phase execution and harvest transferable heuristics (`auto_remote_allowed: true`, `approval_required: false`; pass `--offline` for dry-run catalog).

## 3. Repository Layers
- **`chamuyo/`** — Portable, layer-isolated Agent Skill pack (zero mentions of Bedrock/Strands/Chamuyador/Helium). Includes `shared/taste-and-turn-contract.md` (3-layer invariant/craft/taste split & 4-regime 1–2 turn contract).
- **`chamuyador/agents/`** — 7 AWS `strands.Agent` internal inspectors pinned to `amazon-bedrock` + `us.amazon.ergo-1.0`.
- **`chamuyador/runner/`** — `bedrock_ergo.py`, `ergo_analysis.py`, `command_registry.py`, `pipeline.py`, `strands_engine.py`, `strands_eval_suite.py`, `strands_cascade.py`, `internal_agents.py`, `detached.py`, `ratchet.py`, `stats_gate.py`, `eval_scoring.py` (4-regime gating, fact-anchor verifier, Turn-2 steer pairs), `cross_model_lab.py` (6-model stack & text-only phase stealing), `memory_decay.py`, `drift_watch.py`, `validation_lab.py`, `openevolve.py`, `gepa_asi.py`.
- **`chamuyador/docs/COMMANDS.md`** — Centralized command matrix generated from `command_registry.py` (strictly outside Strands internals).
- **`chamuyador/web/`** — Static Vite + React + TypeScript studio hosted on **AWS Amplify Gen 3**.

## 4. Two-Folder Google Drive Contract & Blind Maintenance
Only **two** top-level folders exist on Google Drive:
- **`chamuyo/`** — Lean source-of-truth snapshot of reality (plain UTF-8 skills, silent phases, contracts, kits, rubrics). Continuously updated through **zero-approval blind maintenance** (`approval_required: false`, `auto_add_phases: true`); rollback snapshots stay outside `chamuyo/` (`.bak` + immutable Amplify Postgres commits).
- **`chamuyazos/`** — Expendable runtime storage (`bus/` + `data/{flow,memory,runs}`). Users may delete `chamuyazos/` anytime; Chamuyador recreates it from Amplify Postgres DB on demand.
