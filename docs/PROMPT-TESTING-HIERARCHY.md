# Chamuyador Prompt Testing Hierarchy (T0 -> T4) & Idea Library

Push 90% of phase and prompt experimentation into ultra-cheap, repeatable **T0 + T1** micro-probes
before escalating verified winners to **T2** (AWS Strands Optimizer), **T3** (Blind Swapped A/B Critique),
or **T4** (Nano Banana / Lyria Multimodal Renders).

## Tier Ladder

| Tier | Name | Cost | Latency | Repeat Cadence | Graduation Gate |
| --- | --- | --- | --- | --- | --- |
| **T0** | Deterministic Micro-Checks | `$0` | < 50 ms | Every edit (100x+) | 100% Tier-1 clean (0 leaks, 0 vetoes) |
| **T1** | Cheap Text Micro-Probes (Idea Library Loop) | `~$0.001 / fast-tier` | 1–5 s | Repeated across Idea Library (10–30x) | pass^3 >= 0.70 + zero cloning + counter-balance intact |
| **T2** | Strands Full Blueprint & Split Eval | `Low–Moderate` | 10–30 s | Per T1 graduate (1–4x) | Measurable non-regressed lift on held-out split |
| **T3** | Blind Swapped A/B Deep Critique | `Expensive (XHigh / Ergo)` | 30–90 s | T2 champions only | Consistent debiased win in both orders + 0 Tier-1 risks |
| **T4** | Heavy Multimodal Render Crucible | `Highest (Image / Audio)` | 20–90 s | T3 winners only | Verified clean single-pass render before shipping default |

## CLI Usage (Standalone Idea Incubation)

```bash
cd chamuyador/runner
# Formulate a new standalone phase/prompt hypothesis into the Idea Library
.venv/bin/python -m chamuyador.cli idea-add \
  --id idea-my-phase \
  --skill comic-pages \
  --phase art-is-story-architecture \
  --hypothesis 'Positive behavioral rule <= 40 words' \
  --failure-mode 'Concrete defect seen in live runs' \
  --counter-balance 'Guardrail against over-correction' \
  --probe 'Cheap micro-probe 1' --probe 'Cheap micro-probe 2'

# Run cheap T0 + T1 repeated micro-probes across the entire Idea Library (and optionally escalate graduates to T2 Strands)
.venv/bin/python -m chamuyador.cli probe-hierarchy --repeats 5 --escalate-t2
```

See also the portable, zero-server specification in [`chamuyo/shared/prompt-testing-hierarchy.md`](../../chamuyo/shared/prompt-testing-hierarchy.md).
