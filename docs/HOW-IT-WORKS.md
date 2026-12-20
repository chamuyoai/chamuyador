# How Chamuyo & Chamuyador Work (Plain-English Guide)

Think of the whole system as **two simple folders** and **two very different speeds**.

## 1. Two Folders Only on Drive
- **`chamuyo/`** — Your tiny, portable **playbook**. Plain UTF-8 text files only (no Google Docs, no `.docx`). Every skill, phase, rubric, and copy-ready kit lives here.
- **`chamuyazos/`** — The **throwaway scratchpad**. Live conversation logs (`data/flow/`), decaying memory (`data/memory/`), `.bak` rollback backups (`data/runs/backups/`), and the shared mailbox (`bus/`). Delete `chamuyazos/` anytime — Chamuyador rebuilds it from Postgres.

## 2. Who Owns What (No Tangled Host Coupling)
- **`chamuyo/` runs anywhere** (local chat, desktop agent, etc.) and never mentions evaluators or cloud APIs.
  - Set `update_mode: "local"` (or leave `remote_location: null`) and it improves itself locally on the spot.
  - Set `update_mode: "remote"` with a `remote_location` and it **defers all edits** to the remote authority, sending local ideas and experiments to `chamuyazos/bus/outbox/proposals/`.
  - Every ordinary run drains unclaimed tasks from `chamuyazos/bus/inbox/` silently (`bus_drain_on_run: true`).
  - During host installation, the host sets up a **10:00 PM nightly schedule** (`nightly_schedule_time: "22:00"`) that sweeps queued runs and fills remaining **expiring** daily allowances via `nightly-quota-fill` (keeping `nightly_quota_reserve_pct` headroom, default `10%`, never burning pay-per-token billed API credits).
- **`chamuyador/`** doesn't know or care which chat app is running `chamuyo/`. Every **3 hours**, it reads live flow logs safely, checks proposals, queues new opportunities, runs AWS Strands evaluations/optimizations, and delegates analysis/summaries strictly to **Amazon Bedrock + Amazon Ergo 1.0** (`us.amazon.ergo-1.0`). Because Bedrock/AWS credits are pay-per-token (not expiring daily resets), Chamuyador **never** drains them with "use it or lose it" filler runs.
- Every command Chamuyador can run is centralized in [COMMANDS.md](COMMANDS.md) — completely outside Strands internals.

## 3. Fast Lane vs. Heavy Media Barrier
- **Fast & aggressive lane (`12` of `13` skills, including IMAGES!):** text, code, routing, teardowns, UI, games, **comics, and `deslopify` posters** all iterate fast with parallel Strands workers (`max_workers=8`), zero approval stalls, and instant non-regression promotion.
- **Media barrier (`song-craft` full audio/song production only):** full rendered song stems are the *only* expensive step — so we lock lyrical prosody, rhythmic pocket, bass-tab math, and creative drive *before* spending render time, while still evolving the prompts fast.

## 4. Auto-Shared Phases & Environment Variants
When two or more skills share the same recurring problem, that step becomes a small atomic silent phase under `chamuyo/shared/phases/` (`<=200` words). When different environments need slightly different rules, we add **variants** under `chamuyo/shared/phases/variants/`:
- `creative-drive-rotation.fast-image.md` — tactile single-turn framing, bold silhouettes, zero plastic sheen.
- `creative-drive-rotation.heavy-video-song.md` — three-beat arc, acoustic room tone, evolving leitmotif.
- `prune-and-tighten.lean-ui.md` — calm editorial surfaces without chrome bloat.
- `prune-and-tighten.mobile-first.md` — single-thumb clarity at 390px.

## 5. Never Repeating "Typical AI" Media
Our new `creative-drive-rotation` phase rotates **6 axes on every single generation** so consecutive images, stories, videos, or songs look directed by different artists:
- Era & geography · Structural engine · Tactile medium · Sonic texture · Emotional temperature · **One explicit AI cliché banned outright**.

## 6. Deep Strands Capabilities (Used vs. Newly Unlocked)
We inspected the installed `strands-agents==1.70.0` and `strands-agents-evals==1.14.0` packages directly:
- **Already active:** `Agent`, `BedrockModel`, `AgentSkills`, `Experiment`, `Optimizer`, `TPE`, `Thompson`, `Pareto`, `WeightedSum`, `BayesBenchModel`, `FileText`, `JsonField`, `SkillLibrary`, `Reflection`, `Split`, `Budget`, `FinalPick`, `AtMost`, and now parallel `max_workers=8` for fast-lane runs.
- **High-leverage opportunities surfaced live (`chamuyador.cli opportunities`):**
  - `Cascade` evaluators (run cheap deterministic checks *before* paid LLM judges).
  - `SkillSelectionAccuracyEvaluator` & `SkillInstructionFollowingEvaluator` (native Chamuyo routing/compliance scoring).
  - `MultimodalOverallQualityEvaluator` & `StereotypingEvaluator` (direct grading for fast image skills & anti-cliché checks).
  - `ExperimentGenerator` (auto-synthesizes cases so every skill hits `n >= 20` statistical power).
  - `Alternate` search + `ToolDescriptions` + `DynamicSkillLibrary` (faster alternating optimization + evolving agent tools).
  - `GraphBuilder` / `Swarm` + `FileSessionManager` (native Strands DAG orchestration & resumable sessions inside `chamuyazos/`).

## 7. Never Fossilizing Model Crutches (Shelf-Life Law)
We assume every future model will be stronger and more multimodal than today's. See [`evolving-model-freedom.md`](../../chamuyo/shared/evolving-model-freedom.md) and the silent `freedom-and-shortcomings-check` phase:
- **`timeless`** — keep hard forever (honesty, safety, fact preservation, zero Turn-1 interrogation, zero leaked telemetry, plain UTF-8 hygiene).
- **`default`** — opinionated starting points (`max_panels_per_page`, `max_font_families`, `coalition_max_skills`, `target_words`, `duration_seconds_cap`, `max_ui_motion_ms`, `lens_mm_pool`) the model is **encouraged to break** when the craft earns it.
- **`expiring-crutch`** — temporary workarounds (`rendered_balloon_words`, `text_only_stage_0`, `burst_seconds`, `max_changed_lines`, `shadow_rehearsal_max_tokens`) designed to retire automatically as richer models arrive.
- **Opinionated Skill Genesis:** never pre-create tidy taxonomy folders. A new skill earns existence only after real recurring pain, a clear spine, and an explicit hated enemy — otherwise merge or delete it.
- **Honest Shortcomings:** lexical routing can miss subtle bilingual subtext, bold guesses occasionally miss taste, proxy scores ≠ human delight, and over-cleaning can sand off soul.
- `lint` includes a non-blocking `restriction_audit` that flags untagged rigid cap phrasing without turning advisories into build blockers.

## 8. Boundaries, 4-Regime 1–2 Turn Gating & Focused 6-Model Stack
- **Taste vs. Invariants & 1–2 Turn Contract ([`taste-and-turn-contract.md`](../../chamuyo/shared/taste-and-turn-contract.md)):** Chamuyo and Chamuyador are built for **1–2 turn conversational processes** (Turn-1 act-first + Turn-2 surgical steer), separating timeless **Hard Invariants**, recurring **Domain Craft**, and session-specific **On-Demand Taste Lenses** across 4 task regimes (`verifiable`, `creative`, `advisory`, `steering`).
- **Boundaries & Handoffs ([`boundaries-and-handoffs.md`](../../chamuyo/shared/boundaries-and-handoffs.md)):** 12 explicit collision pairs (`hard-exclude` vs. `coalition-safe`), provenance edges (`observed | derived | proxy | unknown | unrendered`), untrusted data isolation, cultural/quota boundaries, and compact **Delta Envelopes** (XML fences + stripped scratch + verification sandwich).
- **Scoring Lab (`scoring-lab`):** `CheckEval` atomic veto assertions (`process` vs `outcome`), 4-regime gate policies, deterministic fact-anchor preservation checks, Turn-2 counterfactual steer pairs, position-swapped A/B debiasing, `Bradley-Terry` Soft-Elo with 95% CIs, `Cohen's kappa`, verbosity-bias detection, **`pass@k` vs. `pass^k`** reliability, and a 6-trap `JudgeBench` self-test (`provenance: scoring-lab-local-reference`).
- **Focused 6-Model Stack (`cross-model-lab`):** strictly focused on **6 models** — **Gemini Helium** (day-to-day + song/audio), **Gemini Neon** (higher understanding + song/audio), **Muse** (purely video stitching & production), **Amazon Ergo 1.0** (Chamuyador Bedrock backbone), **Claude Duet** (text-only phase comparison), and **OpenAI Duo** (text-only phase comparison). Chamuyador runs **pure text prompts** on Claude Duet, OpenAI Duo, and Ergo to steal winning 1–2 turn phase patterns — **\$0 spent unless explicitly opted in**.
