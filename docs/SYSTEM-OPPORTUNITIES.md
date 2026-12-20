# Chamuyo & Chamuyador — Prioritized System Opportunities

Evidence-based audit aligned to the **focused 6-model stack** (**Gemini Helium**, **Gemini Neon**, **Muse**, **Amazon Ergo 1.0**, **Claude Duet**, **OpenAI Duo**) and **1–2 turn conversational processes**.

## Tier 1 — Highest Leverage (Unlock Real 1–2 Turn Execution Quality)
1. **Live 1–2 Turn Text-Only Phase-Stealing Probe (Claude Duet × OpenAI Duo × Amazon Ergo)**: run a capped, opt-in pure-text probe comparing how Claude Duet, OpenAI Duo, and Amazon Ergo execute 4 core 1–2 turn phases (`Turn1_P0_intent_and_anchor_compile`, `Turn1_P2_craft_and_anti_cliche`, `Turn1_P3_subtraction_and_adversarial_critic`, and `Turn2_surgical_steer_preservation`) to steal winning heuristics into `chamuyo/` and replace synthetic proxy scores with live `CheckEval` + `Bradley-Terry` + `Cohen's κ` data.
2. **Replace Synthetic Optimizer Formulas with Live A0-vs-A1 + Deterministic Verifier Runs**: wire `strands_engine.py` to score real 1–2 turn model outputs against deterministic verifiers (`validate_bass_tab`, `verify_fact_anchor_preservation`, WCAG static checks) and regime-aware gates (`verifiable` vs. `creative` vs. `advisory` vs. `steering`) instead of algebraic knob formulas.
3. **Wire Unused Installed Strands Primitives for 1–2 Turn Evals**: `strands-agents==1.70.0` / `strands-agents-evals==1.14.0` already ship `Cascade` (cheap deterministic filter before paid LLM judge), `SkillSelectionAccuracyEvaluator`, `SkillInstructionFollowingEvaluator`, `ExperimentGenerator`, and `FileSessionManager`.
4. **Gemini Helium/Neon Song & Audio + Muse Production Handoff**: keep **Gemini Helium** (daily) and **Gemini Neon** (higher understanding) as the exclusive song/audio + text/image hosts, and lock **Muse** strictly as the downstream production target once `comic-pages` and `song-craft` beats lock in 1–2 turns.

## Tier 2 — Closing the Loop & Taste Truth
5. **Turn-2 Counterfactual Steer Mining**: automatically harvest `(Turn-1 prompt, Turn-1 output, Turn-2 steer)` triples from `chamuyazos/data/flow/` via `build_turn2_steer_pair()` to separate untouched hard invariants from on-demand taste deltas.
6. **Human Taste Checkpoints on Comics, Songs & Media**: automated `pass^k` cannot measure whether a silent comic page lands emotionally or a Gemini-generated song hits the right pocket. Add a lightweight 1-click blind A/B preference sheet inside `DeslopifyShowcase` / `EvolutionView` writing directly into `chamuyazos/data/flow/` and feeding Bradley-Terry Soft-Elo.
7. **Eliminate Remaining Repo/Env Drift**:
   - Push local `main` and orphan `sites` branch to `github.com/chismeai/chamuyo` (enables live GitHub Pages + GitHub Actions CI running `check-layers`, `lint`, `pytest`, and `npm test`).
   - Redeploy Amplify `preview` env to match `production` and raise `max_workers` where rate limits allow.

## Tier 3 — Bold Product Bets
8. **Negative-Space Cliché Attractor Fingerprinting**: sample zero-shot outputs from Gemini Helium, Gemini Neon, Claude Duet, and OpenAI Duo on each creative domain to map each model's default cliché tropes and inject concise model-aware anti-cliché cues.
9. **Interactive Longform Continuity Graph (`comic-pages`)**: visualize `[CHAR]`/`[ENV]`/`[PROP]` state deltas, motif callbacks, and `anti_rep_window` heatmaps across multi-page chapters.
10. **Self-Retiring `expiring-crutch` Dashboard**: track A0 (no-skill) vs. A1 (with-skill) over real Helium/Neon upgrades so crutches like `rendered_balloon_words = 8` and `text_only_stage_0` automatically graduate and save tokens.
