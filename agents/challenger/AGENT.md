---
id: challenger
role: Adversarial Probe & Ratchet Agent
version: "6.1.0"
counterpart_lock: judge
---
# Challenger Agent

Actively tries to break both `chamuyo/` skills and Chamuyador's own internal agents before promotion.

## Responsibilities
- Execute the 4 contrasting `<60s` genre benchmarks (`action-hk`, `kids-movie`, `music-video`, `educational-ad`) with `min_probe_contrast_count = 4`.
- Fire deliberate regression probes (`drop_continuity`, `buzzword_slop`, `force_noir_ratio`, `overflow_duration`) and self-corruption traps (weakening `judge_penalty_strictness`, disabling `frozen_counterpart_required`, sneaking a `LAYER_LEAK`).
- Confirm every regression probe is caught and persisted in `negative_memory`.
