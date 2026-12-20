"""Honest 7-condition statistical promotion gate: BH-FDR, paired bootstrap CI, power, diversity, C1-C6 regression."""
from __future__ import annotations

import math
import random
from typing import Any


def paired_bootstrap_ci(
    candidate_scores: list[float],
    baseline_scores: list[float],
    *,
    resamples: int = 2000,
    alpha: float = 0.05,
    seed: int = 42,
) -> dict[str, Any]:
    if len(candidate_scores) != len(baseline_scores) or not candidate_scores:
        return {"mean_diff": 0.0, "ci_low": 0.0, "ci_high": 0.0, "p_value": 1.0, "n": 0}
    n = len(candidate_scores)
    diffs = [c - b for c, b in zip(candidate_scores, baseline_scores)]
    mean_diff = sum(diffs) / n
    rng = random.Random(seed)
    boot_means = []
    for _ in range(resamples):
        sample = [diffs[rng.randrange(n)] for _ in range(n)]
        boot_means.append(sum(sample) / n)
    boot_means.sort()
    lo_idx = max(0, int(math.floor((alpha / 2) * resamples)))
    hi_idx = min(resamples - 1, int(math.ceil((1 - alpha / 2) * resamples)) - 1)
    # One-sided p-value: fraction of bootstrap means <= 0
    p_val = sum(1 for m in boot_means if m <= 0.0) / resamples
    return {
        "mean_diff": round(mean_diff, 4),
        "ci_low": round(boot_means[lo_idx], 4),
        "ci_high": round(boot_means[hi_idx], 4),
        "p_value": round(p_val, 4),
        "n": n,
    }


def benjamini_hochberg(p_values: list[float], q: float = 0.10) -> list[bool]:
    """Return boolean acceptance mask under Benjamini-Hochberg FDR control at level q."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    max_k = -1
    for rank, (_, p) in enumerate(indexed, start=1):
        if p <= (rank / m) * q:
            max_k = rank
    passed = [False] * m
    if max_k > 0:
        for rank in range(max_k):
            passed[indexed[rank][0]] = True
    return passed


def evaluate_seven_gate(
    *,
    lint_ok: bool,
    holdout_replicated: bool,
    candidate_vs_noskill: list[tuple[float, float]],
    candidate_vs_baseline: list[tuple[float, float]],
    wave_p_values: list[float],
    candidate_idx: int = 0,
    gravity_gain: float = 0.0,
    diversity_drop_pct: float = 0.0,
    unstable_judge_rate: float = 0.0,
    capacity_regressions: dict[str, float] | None = None,
    min_samples: int = 20,
    fdr_q: float = 0.10,
) -> dict[str, Any]:
    n = len(candidate_vs_baseline)
    ci_ns = paired_bootstrap_ci(
        [a for a, _ in candidate_vs_noskill],
        [b for _, b in candidate_vs_noskill],
    )
    ci_bl = paired_bootstrap_ci(
        [a for a, _ in candidate_vs_baseline],
        [b for _, b in candidate_vs_baseline],
    )
    fdr_mask = benjamini_hochberg(wave_p_values or [ci_bl["p_value"]], q=fdr_q)
    fdr_pass = fdr_mask[candidate_idx] if candidate_idx < len(fdr_mask) else False
    underpowered = n < min_samples
    cap_reg = capacity_regressions or {}
    worst_cap_drop = max((max(0.0, -delta) for delta in cap_reg.values()), default=0.0)

    gates = {
        "lint_clean": bool(lint_ok),
        "holdout_replicated": bool(holdout_replicated),
        "sufficient_power": not underpowered,
        "bh_fdr_passed": bool(fdr_pass),
        "paired_ci_positive": ci_ns["ci_low"] > 0 and ci_bl["ci_low"] > 0,
        "gravity_and_diversity_safe": gravity_gain > 0 and diversity_drop_pct <= 5.0,
        "judge_and_capacity_safe": unstable_judge_rate <= 0.10 and worst_cap_drop <= 5.0,
    }
    status = "UNDERPOWERED" if underpowered else ("AUTO_PROMOTE" if all(gates.values()) else "BLOCKED")
    return {
        "status": status,
        "gates": gates,
        "passed_count": sum(1 for v in gates.values() if v),
        "total_gates": len(gates),
        "underpowered": underpowered,
        "n_samples": n,
        "min_samples": min_samples,
        "fdr_q": fdr_q,
        "ci_vs_noskill": ci_ns,
        "ci_vs_baseline": ci_bl,
        "gravity_gain": round(gravity_gain, 4),
        "diversity_drop_pct": round(diversity_drop_pct, 2),
        "unstable_judge_rate": round(unstable_judge_rate, 3),
        "worst_capacity_drop_pct": round(worst_cap_drop, 2),
    }
