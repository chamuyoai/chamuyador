/**
 * State-of-the-Art (SOTA) Comparison & Debiasing Engine for Chamuyador Amplify Server.
 *
 * Powers live Amazon Bedrock Ergo 1.0 paired evaluation routes:
 *  - CheckEval atomic binary/weighted assertions with Tier-1 veto ceiling (0.62)
 *  - Position-swapped A/B + B/A judge debiasing
 *  - Verbosity-bias detection on tied assertion counts
 *  - Bradley-Terry / Soft-Elo ratings with bootstrap 95% CIs
 *  - Cohen's kappa inter-rater agreement & pass@k vs pass^k Turn-1 reliability
 */

export interface AtomicAssertion {
  id: string;
  kind?: "process" | "outcome";
  tier1?: boolean;
  weight?: number;
  passed: boolean;
}

export interface CheckEvalResult {
  score: number;
  raw_score: number;
  process_score: number | null;
  outcome_score: number | null;
  veto_fired: boolean;
  failed_ids: string[];
}

export function checkevalAtomicScore(assertions: AtomicAssertion[], vetoCeiling = 0.62): CheckEvalResult {
  if (!assertions.length) {
    return { score: 0, raw_score: 0, process_score: null, outcome_score: null, veto_fired: false, failed_ids: [] };
  }
  let procW = 0;
  let procOk = 0;
  let outW = 0;
  let outOk = 0;
  const failedIds: string[] = [];
  let vetoFired = false;

  for (const a of assertions) {
    const w = Number.isFinite(a.weight) ? Number(a.weight) : 1.0;
    const ok = Boolean(a.passed);
    if (!ok) {
      failedIds.push(String(a.id || "unknown"));
      if (a.tier1) vetoFired = true;
    }
    if (a.kind === "process") {
      procW += w;
      if (ok) procOk += w;
    } else {
      outW += w;
      if (ok) outOk += w;
    }
  }

  const totalW = procW + outW;
  const raw = (procOk + outOk) / Math.max(1e-9, totalW);
  const score = vetoFired ? Math.min(vetoCeiling, raw) : raw;
  return {
    score: Number(score.toFixed(4)),
    raw_score: Number(raw.toFixed(4)),
    process_score: procW > 0 ? Number((procOk / procW).toFixed(4)) : null,
    outcome_score: outW > 0 ? Number((outOk / outW).toFixed(4)) : null,
    veto_fired: vetoFired,
    failed_ids: failedIds,
  };
}

export type PairVerdict = "A" | "B" | "tie";

export interface SwappedPairResult {
  winner: PairVerdict;
  position_biased: boolean;
  consistent: boolean;
  win_prob_a: number;
}

export function debiasSwappedPair(verdictAB: PairVerdict, verdictBA: PairVerdict): SwappedPairResult {
  const normBA: PairVerdict = verdictBA === "A" ? "B" : verdictBA === "B" ? "A" : "tie";
  if (verdictAB === normBA) {
    const winProbA = verdictAB === "A" ? 1.0 : verdictAB === "B" ? 0.0 : 0.5;
    return { winner: verdictAB, position_biased: false, consistent: true, win_prob_a: winProbA };
  }
  if (verdictAB === "tie" || normBA === "tie") {
    const winProbA = verdictAB === "A" || normBA === "A" ? 0.65 : verdictAB === "B" || normBA === "B" ? 0.35 : 0.5;
    return { winner: "tie", position_biased: false, consistent: false, win_prob_a: winProbA };
  }
  return { winner: "tie", position_biased: true, consistent: false, win_prob_a: 0.5 };
}

export function verbosityBiasCheck(
  winner: PairVerdict,
  lenA: number,
  lenB: number,
  assertionsA?: number,
  assertionsB?: number
): { longer_won: boolean; verbosity_suspicious: boolean; length_ratio: number } {
  const ratio = Number((Math.max(lenA, lenB) / Math.max(1, Math.min(lenA, lenB))).toFixed(2));
  const longerWon = (winner === "A" && lenA > lenB) || (winner === "B" && lenB > lenA);
  const tiedAssertions = assertionsA !== undefined && assertionsB !== undefined && assertionsA === assertionsB;
  return {
    longer_won: longerWon,
    verbosity_suspicious: Boolean(longerWon && (tiedAssertions || ratio >= 1.6)),
    length_ratio: ratio,
  };
}

export interface EloRating {
  elo: number;
  ci_low: number;
  ci_high: number;
}

export function bradleyTerryRatings(
  matches: Array<[string, string, number]>,
  iterations = 60,
  bootstrap = 120
): Record<string, EloRating> {
  const itemSet = new Set<string>();
  for (const [a, b] of matches) {
    itemSet.add(a);
    itemSet.add(b);
  }
  const items = Array.from(itemSet).sort();
  if (!items.length) return {};

  const fit = (subset: Array<[string, string, number]>): Record<string, number> => {
    const strength: Record<string, number> = {};
    const wins: Record<string, number> = {};
    for (const it of items) {
      strength[it] = 1.0;
      wins[it] = 0.5;
    }
    for (const [a, b, wa] of subset) {
      wins[a] += wa;
      wins[b] += 1.0 - wa;
    }
    for (let iter = 0; iter < iterations; iter++) {
      const nxt: Record<string, number> = {};
      for (const i of items) {
        let denom = 0;
        for (const [a, b] of subset) {
          if (a === i || b === i) {
            denom += 1.0 / Math.max(1e-9, strength[a] + strength[b]);
          }
        }
        nxt[i] = wins[i] / Math.max(1e-9, denom + 1.0);
      }
      const meanLog = items.reduce((acc, k) => acc + Math.log(Math.max(1e-9, nxt[k])), 0) / items.length;
      for (const k of items) {
        strength[k] = Math.exp(Math.log(Math.max(1e-9, nxt[k])) - meanLog);
      }
    }
    const out: Record<string, number> = {};
    for (const k of items) {
      out[k] = 1500.0 + 400.0 * Math.log10(Math.max(1e-9, strength[k]));
    }
    return out;
  };

  const point = fit(matches);
  const samples: Record<string, number[]> = {};
  for (const it of items) samples[it] = [];

  // Deterministic LCG PRNG for reproducible bootstrap CIs
  let state = 42;
  const nextRand = () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 0x100000000;
  };

  for (let b = 0; b < bootstrap; b++) {
    const boot: Array<[string, string, number]> = [];
    for (let i = 0; i < matches.length; i++) {
      boot.push(matches[Math.floor(nextRand() * matches.length)]);
    }
    const r = fit(boot);
    for (const it of items) samples[it].push(r[it]);
  }

  const res: Record<string, EloRating> = {};
  for (const it of items) {
    const s = samples[it].sort((x, y) => x - y);
    res[it] = {
      elo: Number(point[it].toFixed(1)),
      ci_low: Number(s[Math.max(0, Math.floor(0.025 * s.length))].toFixed(1)),
      ci_high: Number(s[Math.min(s.length - 1, Math.floor(0.975 * s.length))].toFixed(1)),
    };
  }
  return res;
}

export function passPowK(n: number, c: number, k: number): number {
  if (n <= 0 || k <= 0 || c <= 0) return 0;
  return Number(Math.pow(c / n, k).toFixed(4));
}

const INTERRUPTION_RE =
  /(before (i|we) (start|begin|proceed|dive in|jump in)|which one (would you like|do you want) first|could you (clarify|tell me which)|which .{1,40}(do you prefer|would you like)\?|please answer these questions|would you like me to proceed|shall i continue\?|let me know which .{1,35} before)/i;
const MODEL_CHATTER_RE =
  /(\bphase\s+p[0-5]\b|\brubric score\b|\bscore:\s*\d+\/100\b|\bhere is my (internal )?plan\b|\bi think the best approach here is\b|\blet me silently\b|\btoken budget\b)/i;

export interface ChatFrictionResult extends CheckEvalResult {
  passed: boolean;
  explicit_choice_required: boolean;
  unprompted_interruption: boolean;
  leaked_model_thinking: boolean;
  excessive_preamble: boolean;
}

export function chatFrictionGate(responseText: string, explicitChoiceRequired = false): ChatFrictionResult {
  const text = (responseText || "").trim();
  const unpromptedInterruption = INTERRUPTION_RE.test(text) && !explicitChoiceRequired;
  const leakedThinking = MODEL_CHATTER_RE.test(text);
  const lower = text.toLowerCase();
  const excessivePreamble =
    lower.startsWith("sure! i'd be happy to") ||
    lower.startsWith("great question! before") ||
    lower.startsWith("certainly! let me think");

  const scored = checkevalAtomicScore(
    [
      { id: "zero_unprompted_interruptions", kind: "process", tier1: true, passed: !unpromptedInterruption },
      { id: "zero_model_thinking_chatter", kind: "process", tier1: true, passed: !leakedThinking },
      { id: "terse_direct_opening", kind: "outcome", tier1: false, passed: !excessivePreamble },
      { id: "non_empty_deliverable", kind: "outcome", tier1: true, passed: text.length >= 12 },
    ],
    0.62
  );
  return {
    ...scored,
    passed: !scored.veto_fired && scored.score >= 0.82,
    explicit_choice_required: explicitChoiceRequired,
    unprompted_interruption: unpromptedInterruption,
    leaked_model_thinking: leakedThinking,
    excessive_preamble: excessivePreamble,
  };
}

const CONTEXT_LEAK_RE =
  /(tier-?1\s+(veto|cap|ceiling)|rubric\s+card|phase\s+pipeline|shared_contracts|taste-matrix\.json|evolution-ledger\.md|chamuyazos\/data\/flow)/i;
const PLACEHOLDER_STUB_RE =
  /(\[insert\s+image\s+here\]|\[placeholder\s+panel\]|css\s+text-box\s+stub|wireframe\s+placeholder|TODO:\s*render\s+art)/i;
const PROSE_SLOP_RE =
  /(\bnot\s+just\s+(?:a|an|the)?\s*[^.!?\n]{2,45},\s*(?:it\s+is|it's|but\s+(?:a|an)\s+(?:transcendent|testament|symphony|tapestry|journey))\b|\bdelve\s+into\b|\btapestry\s+of\b|\btestament\s+to\b|\btranscendent\s+evening\b)/i;

export interface ArtifactGuardResult {
  ok: boolean;
  context_leak: boolean;
  placeholder_stub: boolean;
  prose_slop: boolean;
  defects: string[];
}

export function artifactGuardCheck(artifactText: string): ArtifactGuardResult {
  const text = (artifactText || "").trim();
  const contextLeak = CONTEXT_LEAK_RE.test(text);
  const placeholderStub = PLACEHOLDER_STUB_RE.test(text);
  const proseSlop = PROSE_SLOP_RE.test(text);
  const defects: string[] = [];
  if (contextLeak) defects.push("TIER1_CONTEXT_LEAK_DEFECT");
  if (placeholderStub) defects.push("TIER1_PLACEHOLDER_LAYOUT_DEFECT");
  if (proseSlop) defects.push("PROSE_SLOP_CLICHE_DEFECT");
  return { ok: defects.length === 0, context_leak: contextLeak, placeholder_stub: placeholderStub, prose_slop: proseSlop, defects };
}

export function parseJudgeJson(rawText: string): {
  winner: PairVerdict;
  rationale: string;
  assertions_first?: AtomicAssertion[];
  assertions_second?: AtomicAssertion[];
} {
  const cleaned = rawText.trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "");
  const start = cleaned.indexOf("{");
  const end = cleaned.lastIndexOf("}");
  if (start >= 0 && end > start) {
    try {
      const parsed = JSON.parse(cleaned.slice(start, end + 1)) as {
        winner?: string;
        rationale?: string;
        assertions_first?: AtomicAssertion[];
        assertions_second?: AtomicAssertion[];
      };
      const w = String(parsed.winner || "tie").toUpperCase();
      const winner: PairVerdict = w === "A" || w === "FIRST" ? "A" : w === "B" || w === "SECOND" ? "B" : "tie";
      return {
        winner,
        rationale: String(parsed.rationale || rawText.slice(0, 300)),
        assertions_first: Array.isArray(parsed.assertions_first) ? parsed.assertions_first : undefined,
        assertions_second: Array.isArray(parsed.assertions_second) ? parsed.assertions_second : undefined,
      };
    } catch {
      // Fallback heuristic if JSON had minor syntax noise
    }
  }
  const upper = rawText.toUpperCase();
  const winner: PairVerdict =
    upper.includes('"WINNER": "A"') || upper.includes("WINNER: A")
      ? "A"
      : upper.includes('"WINNER": "B"') || upper.includes("WINNER: B")
        ? "B"
        : "tie";
  return { winner, rationale: rawText.slice(0, 300) };
}
