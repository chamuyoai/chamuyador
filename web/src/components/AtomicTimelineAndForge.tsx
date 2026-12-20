import { useMemo, useState } from "react";
import {
  AlertOctagon,
  ArrowRight,
  CheckCircle2,
  Clock,
  Flame,
  ShieldAlert,
  Sparkles,
  XCircle,
} from "lucide-react";
import type {
  AtomicLedgerRecord,
  EvolutionTimelineNode,
  PossibilityForgeBet,
} from "../lib/types";

interface Props {
  timeline?: EvolutionTimelineNode[];
  atomicLedger?: AtomicLedgerRecord[];
  forgeBets?: PossibilityForgeBet[];
}

function verdictStyle(v: AtomicLedgerRecord["verdict"]) {
  if (v === "PASS") return "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/35";
  if (v === "FAIL") return "bg-rose-500/12 text-rose-700 dark:text-rose-300 border-rose-500/35";
  if (v === "VETO") return "bg-red-600/15 text-red-700 dark:text-red-300 border-red-500/40";
  if (v === "AUDIT_CORRECTION") return "bg-amber-500/15 text-amber-800 dark:text-amber-300 border-amber-500/40";
  return "bg-sky-500/12 text-sky-700 dark:text-sky-300 border-sky-500/35";
}

function categoryBadge(c: EvolutionTimelineNode["category"]) {
  if (c === "failure-caught") return "bg-rose-500/15 text-rose-700 dark:text-rose-300";
  if (c === "breakthrough") return "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300";
  if (c === "permutation") return "bg-violet-500/15 text-violet-700 dark:text-violet-300";
  if (c === "baseline-audit") return "bg-amber-500/15 text-amber-800 dark:text-amber-300";
  return "bg-sky-500/15 text-sky-700 dark:text-sky-300";
}

export function AtomicTimelineAndForge({ timeline = [], atomicLedger = [], forgeBets = [] }: Props) {
  const [verdictFilter, setVerdictFilter] = useState<string>("ALL");

  const filteredAtomic = useMemo(() => {
    if (verdictFilter === "ALL") return atomicLedger;
    return atomicLedger.filter((a) => a.verdict === verdictFilter);
  }, [atomicLedger, verdictFilter]);

  return (
    <div className="space-y-6">
      {/* 1. Chronological Evolution Timeline */}
      {timeline.length > 0 && (
        <section className="border border-[var(--border)] rounded-2xl bg-[var(--surface)] p-5 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div>
              <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--ink-faint)] flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-[var(--accent)]" />
                Chronological Evolution Spine
              </div>
              <h2 className="font-display text-2xl font-medium text-[var(--ink)]">
                Evolution Timeline
              </h2>
            </div>
            <span className="text-xs font-mono-num text-[var(--ink-faint)]">
              {timeline.length} verified milestones
            </span>
          </div>

          <div className="relative pl-6 border-l-2 border-[var(--border)] space-y-5">
            {timeline.map((node) => (
              <div key={node.id} className="relative">
                <span className="absolute -left-[31px] top-1.5 w-3.5 h-3.5 rounded-full bg-[var(--surface)] border-2 border-[var(--accent)]" />
                <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)]/60 p-4 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono-num text-[11px] text-[var(--ink-faint)]">{node.date}</span>
                      <span className="font-mono-num text-[11px] px-2 py-0.5 rounded bg-[var(--surface)] border border-[var(--border)] text-[var(--ink)]">
                        {node.version}
                      </span>
                      <span className={`font-mono-num text-[10px] uppercase px-2 py-0.5 rounded ${categoryBadge(node.category)}`}>
                        {node.category}
                      </span>
                    </div>
                    <span className="font-mono-num text-xs font-semibold text-emerald-700 dark:text-emerald-300 bg-emerald-500/12 px-2 py-0.5 rounded">
                      {node.delta_label}
                    </span>
                  </div>
                  <h3 className="text-sm font-semibold text-[var(--ink)]">{node.title}</h3>
                  <p className="text-xs text-[var(--ink-muted)]">
                    <strong className="text-[var(--ink)]">Prompt / Trigger:</strong> {node.trigger_prompt}
                  </p>
                  <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono-num">
                    <span className="px-2 py-0.5 rounded bg-[var(--surface)] border border-[var(--border)] text-[var(--ink-muted)]">
                      Before: {node.before_metric}
                    </span>
                    <ArrowRight className="w-3.5 h-3.5 text-[var(--ink-faint)]" />
                    <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300">
                      After: {node.after_metric}
                    </span>
                  </div>
                  <p className="text-xs text-[var(--ink-muted)] leading-relaxed">{node.what_changed}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* 2. Atomic Success & Failure Ledger */}
      {atomicLedger.length > 0 && (
        <section className="border border-[var(--border)] rounded-2xl bg-[var(--surface)] p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
            <div>
              <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--ink-faint)]">
                Ran This Prompt → Got This Result → Exact Why → Rule Born
              </div>
              <h2 className="font-display text-2xl font-medium text-[var(--ink)]">
                Atomic Success &amp; Failure Ledger
              </h2>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {["ALL", "PASS", "FAIL", "VETO", "AUDIT_CORRECTION", "HONEST_REFUSAL"].map((v) => (
                <button
                  key={v}
                  type="button"
                  onClick={() => setVerdictFilter(v)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-mono-num border transition cursor-pointer ${
                    verdictFilter === v
                      ? "bg-[var(--ink)] text-[var(--bg)] border-[var(--ink)]"
                      : "border-[var(--border)] text-[var(--ink-muted)] hover:border-[var(--ink)]"
                  }`}
                >
                  {v}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            {filteredAtomic.map((rec) => (
              <article
                key={rec.id}
                className="rounded-xl border border-[var(--border)] bg-[var(--bg)]/60 p-4 space-y-2.5 flex flex-col justify-between"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[10px] font-mono-num font-semibold ${verdictStyle(rec.verdict)}`}>
                      {rec.verdict === "PASS" && <CheckCircle2 className="w-3 h-3" />}
                      {rec.verdict === "FAIL" && <XCircle className="w-3 h-3" />}
                      {rec.verdict === "VETO" && <AlertOctagon className="w-3 h-3" />}
                      {rec.verdict === "AUDIT_CORRECTION" && <ShieldAlert className="w-3 h-3" />}
                      {rec.verdict}
                    </span>
                    <span className="text-[10px] font-mono-num text-[var(--ink-faint)]">
                      {rec.stack} · {rec.skill}
                    </span>
                  </div>

                  <div className="text-xs">
                    <span className="font-mono-num text-[10px] uppercase tracking-wider text-[var(--ink-faint)] block">
                      1. Prompt Run ({rec.probe_or_phase})
                    </span>
                    <p className="text-[var(--ink)] font-medium mt-0.5">{rec.prompt}</p>
                  </div>

                  <div className="text-xs">
                    <span className="font-mono-num text-[10px] uppercase tracking-wider text-[var(--ink-faint)] block">
                      2. Result Observed
                    </span>
                    <p className="text-[var(--ink-muted)] mt-0.5">{rec.result_snippet}</p>
                  </div>

                  <div className="text-xs">
                    <span className="font-mono-num text-[10px] uppercase tracking-wider text-[var(--ink-faint)] block">
                      3. Exact Why
                    </span>
                    <p className="text-[var(--ink-muted)] mt-0.5">{rec.why}</p>
                  </div>
                </div>

                <div className="pt-2 border-t border-[var(--border)]/70 text-xs">
                  <span className="font-mono-num text-[10px] uppercase tracking-wider text-[var(--accent)] block">
                    4. Rule / Fix Born
                  </span>
                  <p className="text-[var(--ink)] mt-0.5">{rec.rule_or_fix_born}</p>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* 3. Aggressive Possibility Forge */}
      {forgeBets.length > 0 && (
        <section className="border border-[var(--border)] rounded-2xl bg-[var(--surface)] p-5 space-y-4">
          <div>
            <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--accent)] flex items-center gap-1.5">
              <Flame className="w-3.5 h-3.5" />
              Bold Ideation · Contrarian Bets · Non-Incremental Testing
            </div>
            <h2 className="font-display text-2xl font-medium text-[var(--ink)]">
              Aggressive Possibility Forge
            </h2>
            <p className="text-xs text-[var(--ink-muted)] mt-0.5">
              High-leverage experiments synthesized from real 6-stack baseline gaps and hot shared phases—each with an explicit kill criterion.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            {forgeBets.map((bet) => (
              <div key={bet.id} className="rounded-xl border border-[var(--border)] bg-[var(--bg)]/60 p-4 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1 text-[10px] font-mono-num uppercase px-2 py-0.5 rounded bg-[var(--accent)]/15 text-[var(--accent)] font-semibold">
                    <Sparkles className="w-3 h-3" /> {bet.strategy}
                  </span>
                  <span className="text-[10px] font-mono-num text-[var(--ink-faint)]">
                    {bet.target_phases.join(", ")}
                  </span>
                </div>
                <h3 className="text-sm font-semibold text-[var(--ink)]">{bet.title}</h3>
                <p className="text-xs text-[var(--ink-muted)]">{bet.bold_hypothesis}</p>
                <div className="text-xs bg-[var(--surface)] border border-[var(--border)] rounded-lg p-2.5 space-y-1">
                  <div>
                    <strong className="text-[var(--ink)]">Contrarian Bet:</strong>{" "}
                    <span className="text-[var(--ink-muted)]">{bet.contrarian_bet}</span>
                  </div>
                  <div>
                    <strong className="text-[var(--ink)]">Starter Test:</strong>{" "}
                    <span className="text-[var(--ink-muted)]">{bet.starter_prompt}</span>
                  </div>
                  <div>
                    <strong className="text-rose-700 dark:text-rose-300">Kill Criterion:</strong>{" "}
                    <span className="text-[var(--ink-muted)]">{bet.kill_criterion}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
