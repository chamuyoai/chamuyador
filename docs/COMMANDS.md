# Chamuyador Centralized Command Reference

Generated from [`chamuyador/runner/chamuyador/command_registry.py`](../runner/chamuyador/command_registry.py) — strictly outside Strands internals.
Regenerate anytime via:

```bash
cd chamuyador/runner
.venv/bin/python -m chamuyador.cli commands --markdown --out ../docs/COMMANDS.md
```

## Command Matrix

| Command | Category | Owner Module | Ergo AI | Strands | Paid/Net | Mutates `chamuyo/` |
|---|---|---|---|---|---|---|
| `check-layers` | `guardrail` | `chamuyador.checks` | no | no | no | no |
| `lint` | `guardrail` | `chamuyador.checks` | no | no | no | no |
| `pack` | `guardrail` | `chamuyador.checks` | no | no | no | no |
| `export-oss` | `guardrail` | `chamuyador.cli` | no | no | no | no |
| `build-thin-shell` | `guardrail` | `chamuyador.cli` | no | no | no | no |
| `ergo-status` | `analysis` | `chamuyador.bedrock_ergo` | no | no | no | no |
| `analyze` | `analysis` | `chamuyador.ergo_analysis` | yes | no | yes | no |
| `commands` | `analysis` | `chamuyador.command_registry` | no | no | no | no |
| `opportunities` | `analysis` | `chamuyador.velocity_and_variants` | no | yes | no | no |
| `routing-lab` | `evaluation` | `chamuyador.routing_lab` | no | yes | no | no |
| `scoring-lab` | `evaluation` | `chamuyador.eval_scoring` | no | no | no | no |
| `cross-model-lab` | `analysis` | `chamuyador.cross_model_lab` | yes | no | yes | no |
| `ecosystem-review` | `evaluation` | `chamuyador.ecosystem_review` | no | yes | no | no |
| `idea-add` | `evaluation` | `chamuyador.prompt_hierarchy` | no | no | no | no |
| `probe-hierarchy` | `evaluation` | `chamuyador.prompt_hierarchy` | no | yes | no | no |
| `possibility-factory` | `evaluation` | `chamuyador.possibility_factory` | no | no | no | no |
| `eval-or-optimize` | `evaluation` | `chamuyador.possibility_factory` | no | no | no | no |
| `log-turn` | `bus` | `chamuyador.pipeline` | no | no | no | no |
| `ingest-flow` | `bus` | `chamuyador.strands_eval_suite` | no | no | no | no |
| `decay` | `bus` | `chamuyador.memory_decay` | no | no | no | no |
| `run-pipeline` | `bus` | `chamuyador.pipeline` | no | yes | no | no |
| `validate-lab` | `evaluation` | `chamuyador.validation_lab` | no | no | no | no |
| `ratchet` | `evaluation` | `chamuyador.ratchet` | no | no | no | no |
| `evolve` | `strands` | `chamuyador.evolution_loop` | yes | yes | yes | yes |
| `eval-suite` | `evaluation` | `chamuyador.strands_eval_suite` | no | yes | no | no |
| `strands-optimize` | `optimization` | `chamuyador.strands_engine` | no | yes | no | no |
| `self-optimize` | `fleet` | `chamuyador.internal_agents` | yes | yes | yes | no |
| `create-spec` | `optimization` | `chamuyador.detached` | yes | yes | no | no |
| `run-detached` | `optimization` | `chamuyador.detached` | yes | yes | yes | no |
| `export-snapshot` | `sync` | `chamuyador.snapshot_builder` | no | yes | no | no |
| `export-sync-head` | `sync` | `chamuyador.vault_sync` | no | no | no | no |
| `apply-sync-head` | `sync` | `chamuyador.vault_sync` | no | no | no | yes |
| `baseline-radar` | `analysis` | `chamuyador.baseline_and_usage_engine` | no | no | no | no |
| `research-profile` | `analysis` | `chamuyador.research_permutation_lab` | no | no | no | no |
| `ergo-smoke` | `evaluation` | `chamuyador.bedrock_ergo` | yes | yes | yes | no |
| `serve-bridge` | `server` | `chamuyador.bridge_server` | no | yes | no | no |

## Details

### `check-layers`
- **Purpose**: Enforce the Layer Firewall, plain-UTF-8 format guard, and secret/Drive-ID leak scan across chamuyo/.
- **Owner**: `chamuyador.checks` (`guardrail`)
- **Usage**: `python -m chamuyador.cli check-layers`
- **Outputs**: JSON report {ok, scanned_files, findings[]}; exit 1 on any finding.

### `lint`
- **Purpose**: Check version parity, phase word budget (<=200w), silent mode, dead knobs, rubric cards, and boilerplate uniqueness.
- **Owner**: `chamuyador.checks` (`guardrail`)
- **Usage**: `python -m chamuyador.cli lint`
- **Outputs**: JSON lint report {ok, version, skills_checked, phases_checked, dead_knobs, tier1_count, warn_count}.

### `pack`
- **Purpose**: Compile self-contained .skill archives (zero '../' parent refs) and manifest.json.
- **Owner**: `chamuyador.checks` (`guardrail`)
- **Usage**: `python -m chamuyador.cli pack --out <dir> [--no-zip]`
- **Outputs**: <dir>/*.skill + <dir>/manifest.json.

### `export-oss`
- **Purpose**: Export the leak-proof Community OSS Edition containing ONLY visibility='oss' subskills (deslopify, comic-pages, story-sparks, bass-practice, regional-es-en) and verify zero private leaks.
- **Owner**: `chamuyador.cli` (`guardrail`)
- **Usage**: `python -m chamuyador.cli export-oss --out <dir> [--zip <file>]`
- **Outputs**: public/chamuyo/ tree + optional chamuyo-oss-starter.zip.

### `build-thin-shell`
- **Purpose**: Build a scanner-safe 2-file installed shell (SKILL.md + ROUTING-INDEX.json) backed by Drive chamuyo-sync-head.json.
- **Owner**: `chamuyador.cli` (`guardrail`)
- **Usage**: `python -m chamuyador.cli build-thin-shell --out <dir> [--zip <file>]`
- **Outputs**: 2-file thin shell directory + optional chamuyo-thin-shell.zip.

### `ergo-status`
- **Purpose**: Display active Amazon Bedrock + Amazon Ergo 1.0 cross-region inference profile policy.
- **Owner**: `chamuyador.bedrock_ergo` (`analysis`)
- **Usage**: `python -m chamuyador.cli ergo-status`
- **Outputs**: JSON model_policy block (us.amazon.ergo-1.0 / global.amazon.ergo-1.0).

### `analyze`
- **Purpose**: Drive Chamuyador's analysis and executive summaries via Amazon Ergo 1.0 over flows, evicted memory, eval scores, and local proposals.
- **Owner**: `chamuyador.ergo_analysis` (`analysis`)
- **Usage**: `python -m chamuyador.cli analyze [--chamuyazos-root <dir>] [--live-bedrock] [--model-id us.amazon.ergo-1.0] [--region us-east-1] [--max-tokens 1024] [--out <file>]`
- **Outputs**: JSON analysis envelope written to chamuyazos/bus/outbox/radar/latest-ergo-analysis.json (status: executed | blocked_aws_allowlist | offline_no_ai).

### `commands`
- **Purpose**: Print the centralized command registry as JSON or regenerate chamuyador/docs/COMMANDS.md.
- **Owner**: `chamuyador.command_registry` (`analysis`)
- **Usage**: `python -m chamuyador.cli commands [--markdown] [--out <file>]`
- **Outputs**: JSON array or Markdown reference table.

### `opportunities`
- **Purpose**: Report fast-aggressive vs video/song barrier lanes, shared phase reuse, environment variants, rotated creative drives, and live installed Strands opportunities.
- **Owner**: `chamuyador.velocity_and_variants` (`analysis`)
- **Usage**: `python -m chamuyador.cli opportunities [--out <file>]`
- **Outputs**: JSON velocity_and_variants.v1 report.

### `routing-lab`
- **Purpose**: Compare frontmatter description strategies across 106 EN/ES prompts, 25 unseen holdouts, and 20 adversarial boundary stress probes.
- **Owner**: `chamuyador.routing_lab` (`evaluation`)
- **Usage**: `python -m chamuyador.cli routing-lab [--out <file>]`
- **Outputs**: JSON routing_lab.v2 report (provenance: routing-lab-local-proxy).

### `scoring-lab`
- **Purpose**: Run CheckEval atomic veto assertions, swapped-order position debiasing, Bradley-Terry Soft-Elo, Cohen's kappa, verbosity bias check, pass@k vs pass^k, and 6-trap JudgeBench probe.
- **Owner**: `chamuyador.eval_scoring` (`evaluation`)
- **Usage**: `python -m chamuyador.cli scoring-lab [--out <file>]`
- **Outputs**: JSON scoring_lab.v1 report (provenance: scoring-lab-local-reference).

### `cross-model-lab`
- **Purpose**: Always-allowed live pure-text prompt comparison across Claude, OpenAI (Bedrock Mantle + Converse), Amazon Ergo, and Bedrock peers, scored with CheckEval + Chat Friction Gate + Artifact Guards (pass --offline for $0 dry-run catalog).
- **Owner**: `chamuyador.cross_model_lab` (`analysis`)
- **Usage**: `python -m chamuyador.cli cross-model-lab [--skill all|<name>] [--region us-east-1] [--max-tokens 1400] [--prompt <text>] [--offline] [--out <file>]`
- **Outputs**: JSON cross_model_lab.v2 report + persisted chamuyazos/data/runs/cross-model-runs-latest.json.

### `ecosystem-review`
- **Purpose**: All-skills holistic graph review: pairwise overlap matrix, missing shared phase detector, orphan/thin-eval/crutch audit, real Strands Cascade check, bass tab verification, and Top-5 actions.
- **Owner**: `chamuyador.ecosystem_review` (`evaluation`)
- **Usage**: `python -m chamuyador.cli ecosystem-review [--out <file>]`
- **Outputs**: JSON ecosystem_review.v1 report (provenance: ecosystem-review-local-verify).

### `idea-add`
- **Purpose**: Formulate and persist a standalone phase/prompt hypothesis with counter-balance and cheap T1 micro-probes into chamuyazos/data/ideas/idea-library.jsonl.
- **Owner**: `chamuyador.prompt_hierarchy` (`evaluation`)
- **Usage**: `python -m chamuyador.cli idea-add --id <id> --skill <skill> --hypothesis <text> --failure-mode <text> --counter-balance <text> --probe <text>`
- **Outputs**: JSON idea entry saved to chamuyazos/data/ideas/idea-library.jsonl.

### `probe-hierarchy`
- **Purpose**: Run the 5-Tier Prompt Testing Hierarchy (T0 deterministic + T1 repeated cheap micro-probes over the Idea Library), computing pass^3 and optionally escalating graduates to T2 Strands.
- **Owner**: `chamuyador.prompt_hierarchy` (`evaluation`)
- **Usage**: `python -m chamuyador.cli probe-hierarchy [--idea <id>] [--repeats 5] [--escalate-t2] [--markdown] [--out <file>]`
- **Outputs**: JSON prompt_testing_hierarchy.v1 report (or PROMPT-TESTING-HIERARCHY.md with --markdown).

### `possibility-factory`
- **Purpose**: Run wide-genesis Possibility Factory exploration: domain layers, dynamic dimensions, vocabulary/types, 5 candidate rubric archetypes meta-validated on discrimination/traps/risk, and 5 candidate phase types per subskill.
- **Owner**: `chamuyador.possibility_factory` (`evaluation`)
- **Usage**: `python -m chamuyador.cli possibility-factory [--skill all|<name>] [--out <file>]`
- **Outputs**: JSON possibility_factory_pack.v1 report saved to chamuyazos/data/runs/possibility-factory/genesis-all-subskills.json.

### `eval-or-optimize`
- **Purpose**: Score a text-heavy subskill output against its evolving rubric first; pass stops immediately (0 iterations), failure triggers targeted bounded optimization strictly capped at 5 iterations evolving both phases and rubric dimensions.
- **Owner**: `chamuyador.possibility_factory` (`evaluation`)
- **Usage**: `python -m chamuyador.cli eval-or-optimize --skill <name> --input-file <path> [--repair-file <path>...] [--mode standard|maintenance|interpretation] [--max-iterations 5]`
- **Outputs**: JSON failure_triggered_opt.v1 report + appended meta-learning in chamuyazos/data/runs/possibility-factory/meta-learnings.jsonl.

### `log-turn`
- **Purpose**: Append one plain-UTF-8 conversation tracking event into expendable chamuyazos/data/flow/<skill>.jsonl.
- **Owner**: `chamuyador.pipeline` (`bus`)
- **Usage**: `python -m chamuyador.cli log-turn --skill <name> [--source <host>] [--event turn1|signal] [--signal accept|steer|regen|abandon] [--missed-phase <id>] [--note <text>]`
- **Outputs**: JSON confirmation + appended JSONL line.

### `ingest-flow`
- **Purpose**: Parse host conversation JSONL logs into signal counts, accept rate, top missed_phase hotspots, and blind-maintenance readiness.
- **Owner**: `chamuyador.strands_eval_suite` (`bus`)
- **Usage**: `python -m chamuyador.cli ingest-flow <flow.jsonl> [--out <file>]`
- **Outputs**: JSON flow_ingest summary.

### `decay`
- **Purpose**: Apply exponential half-life TTL decay (evict <0.15) and contradiction eviction (contra >=2) to a memory JSONL file.
- **Owner**: `chamuyador.memory_decay` (`bus`)
- **Usage**: `python -m chamuyador.cli decay <memory.jsonl>`
- **Outputs**: JSON {kept_count, evicted_count, kept[], evicted[]}.

### `run-pipeline`
- **Purpose**: Host-agnostic 3-hour poll: ingest flows, inspect outbox/proposals/, decay memory, verify guardrails, run Strands eval-suite + optimizer + ratchet + self-optimize, and queue inbox task packets.
- **Owner**: `chamuyador.pipeline` (`bus`)
- **Usage**: `python -m chamuyador.cli run-pipeline [--chamuyazos-root <dir>] [--seed 42] [--out <file>]`
- **Outputs**: chamuyazos/data/runs/connected-pipeline/latest-report.json + bus/outbox/results/latest-pipeline.json + queued bus/inbox/ packets.

### `validate-lab`
- **Purpose**: Evaluate rubric profiles v1-v4 for ceiling saturation, discrimination index, and calibration blind spots.
- **Owner**: `chamuyador.validation_lab` (`evaluation`)
- **Usage**: `python -m chamuyador.cli validate-lab`
- **Outputs**: JSON validation_lab report.

### `ratchet`
- **Purpose**: Verify monotonic champion progression across 4 contrasting <60s genre benchmarks plus negative-memory regression probes.
- **Owner**: `chamuyador.ratchet` (`evaluation`)
- **Usage**: `python -m chamuyador.cli ratchet [--next]`
- **Outputs**: JSON ratchet summary with monotonic_verified flag.

### `evolve`
- **Purpose**: Closed-loop Strands self-evolution: baseline check -> Alternate TPE + LearningsProposer/Ergo Reflection -> guarded apply with .bak -> full on-disk re-check -> monotonic keep or automatic rollback.
- **Owner**: `chamuyador.evolution_loop` (`strands`)
- **Usage**: `python -m chamuyador.cli evolve [--skill <name>|all] [--apply] [--offline-ci] [--seed 42] [--out <file>]`
- **Outputs**: Before/after verification bundle written to chamuyazos/data/runs/evolution/<skill>-latest.json + clean evolution-ledger.md entry when kept.

### `eval-suite`
- **Purpose**: Execute real AWS strands_evals.Experiment evaluations across one skill or all skills with row deduplication and 7-gate statistics.
- **Owner**: `chamuyador.strands_eval_suite` (`evaluation`)
- **Usage**: `python -m chamuyador.cli eval-suite [--skill all|<name>] [--flow <jsonl>] [--seed 42] [--out <file>]`
- **Outputs**: JSON strands_eval_suite report (provenance: strands-local-verify).

### `strands-optimize`
- **Purpose**: Run AWS strands_evals.optimization.Optimizer (TPE/Thompson, BayesBenchModel, Pareto/WeightedSum) on one skill.
- **Owner**: `chamuyador.strands_engine` (`optimization`)
- **Usage**: `python -m chamuyador.cli strands-optimize --skill <name> [--search tpe|thompson] [--objective weighted|pareto|efficiency] [--rollouts 20] [--iterations 3] [--seed 42]`
- **Outputs**: JSON strands_result.v1 report.

### `self-optimize`
- **Purpose**: Run Chamuyador's 7 internal strands.Agent inspectors and recursive self-optimization under the Frozen-Counterpart Lock (live Bedrock optional).
- **Owner**: `chamuyador.internal_agents` (`fleet`)
- **Usage**: `python -m chamuyador.cli self-optimize [--rollouts 48] [--iterations 3] [--seed 7] [--live-bedrock] [--model-id us.amazon.ergo-1.0] [--region us-east-1]`
- **Outputs**: JSON fleet report + self_optimization verdict.

### `create-spec`
- **Purpose**: Create a SHA-256-signed detached experiment spec pinned to Amazon Bedrock Ergo 1.0.
- **Owner**: `chamuyador.detached` (`optimization`)
- **Usage**: `python -m chamuyador.cli create-spec --skill <name> --out <spec.json> [--runtime bedrock-ergo-us-east-1] [--model-id us.amazon.ergo-1.0] [--region us-east-1] [--live-bedrock] [--search tpe|thompson] [--objective weighted|pareto|efficiency] [--rollouts 24]`
- **Outputs**: Signed <spec.json> (chamuyador.detached_experiment.v1).

### `run-detached`
- **Purpose**: Verify SHA-256 and Bedrock Ergo policy on a detached spec, then execute Waves 0-4 and real Strands Optimizer.
- **Owner**: `chamuyador.detached` (`optimization`)
- **Usage**: `python -m chamuyador.cli run-detached <spec.json> [--out-dir runs]`
- **Outputs**: <out-dir>/<experiment_id>.result.json (chamuyador.detached_result.v1).

### `export-snapshot`
- **Purpose**: Build the static JSON snapshot powering the Chamuyador Studio UI (includes latest connected_pipeline report if present).
- **Owner**: `chamuyador.snapshot_builder` (`sync`)
- **Usage**: `python -m chamuyador.cli export-snapshot --out <snapshot.json> [--packed-dir <dir>]`
- **Outputs**: JSON snapshot.json.

### `export-sync-head`
- **Purpose**: Export the slim chamuyo.sync_head.v1 bundle (active skills, phases, contracts, kits, rubrics, scripts) for thin chamuyo installs.
- **Owner**: `chamuyador.vault_sync` (`sync`)
- **Usage**: `python -m chamuyador.cli export-sync-head --out <bundle.json>`
- **Outputs**: JSON chamuyo-sync-head.json.

### `apply-sync-head`
- **Purpose**: Safely materialize a verified chamuyo.sync_head.v1 bundle onto a target directory (blocks path traversal).
- **Owner**: `chamuyador.vault_sync` (`sync`)
- **Usage**: `python -m chamuyador.cli apply-sync-head <bundle.json> --target <dir>`
- **Outputs**: JSON {ok, written_files, head_sha}.

### `baseline-radar`
- **Purpose**: Ingest per-model Drive baselines (Gemini, Muse Spark, Claude) and rich record_keeper runs, compute the Usage x Divergence Hot-Phase Opportunity Radar (deferring unused scenarios), and build the Amplify DB historical backup bundle.
- **Owner**: `chamuyador.baseline_and_usage_engine` (`analysis`)
- **Usage**: `python -m chamuyador.cli baseline-radar [--chamuyazos-root <dir>] [--out <file>]`
- **Outputs**: JSON baseline_and_usage_radar.v1 report + Amplify DB backup payload.

### `research-profile`
- **Purpose**: Run Stage-0 Deep Research: Default A0 Starter-Prompt Audit -> Taguchi L4 Focused Orthogonal Permutations -> Main-Effect Isolation & Smart Crossover P5.
- **Owner**: `chamuyador.research_permutation_lab` (`analysis`)
- **Usage**: `python -m chamuyador.cli research-profile [--connection <desc>] [--chamuyazos-root <dir>] [--out <file>]`
- **Outputs**: JSON deep_research_permutation_profile.v1 report.

### `ergo-smoke`
- **Purpose**: Run a lightweight single-agent Amazon Bedrock Ergo 1.0 health check (no multi-agent Bedrock fleet).
- **Owner**: `chamuyador.bedrock_ergo` (`evaluation`)
- **Usage**: `python -m chamuyador.cli ergo-smoke [--model-id us.amazon.ergo-1.0] [--region us-east-1]`
- **Outputs**: JSON {ok, mode, model_id, region, latency_ms, response_preview, error, remediation}.

### `serve-bridge`
- **Purpose**: Start the optional local Starlette/Uvicorn bridge exposing health & live local Strands execution to the studio UI.
- **Owner**: `chamuyador.bridge_server` (`server`)
- **Usage**: `python -m chamuyador.cli serve-bridge [--host 127.0.0.1] [--port 8787]`
- **Outputs**: HTTP server on <host>:<port>.
