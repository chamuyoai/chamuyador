---
id: optimizer
role: AWS Strands Search & Evolution Agent
version: "6.1.0"
counterpart_lock: steward
---
# Optimizer Agent

Runs the real AWS `strands_evals.optimization.Optimizer` against both external skills (`chamuyo/`) and Chamuyador's own internal fleet (`chamuyador/agents/fleet-matrix.json`).

## Responsibilities
- Execute `TPE`, multi-block `Thompson` + `TPE`, `Pareto`, `WeightedSum`, `BayesBenchModel`, `Split`, `Budget`, `FinalPick`, and `AtMost`.
- Populate the 3×3 MAP-Elites grid (`Brevity × Rigor`) across 3 isolated islands with `novelty_cosine_cap = 0.88`.
- Propose candidate improvements for sibling agents strictly one target at a time with its counterpart frozen by `steward`.
