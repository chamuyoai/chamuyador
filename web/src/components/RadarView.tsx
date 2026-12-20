import { useState } from "react";
import { Check, Plus, Trash2, X } from "lucide-react";
import { computeDecayedConfidence } from "../lib/detached";
import type { ChangePacket } from "../lib/store";
import type { OpportunityItem, Snapshot } from "../lib/types";

interface Props {
  snapshot: Snapshot;
  dismissed: string[];
  onDismiss: (id: string) => void;
  changeQueue: ChangePacket[];
  onQueueChange: (items: ChangePacket[]) => void;
}

export function RadarView({ snapshot, dismissed, onDismiss, changeQueue, onQueueChange }: Props) {
  const [simDays, setSimDays] = useState(0);
  const [shelf, setShelf] = useState("all");

  const visibleOpps = snapshot.opportunities.filter((o) => !dismissed.includes(o.id));
  const queueOpp = (o: OpportunityItem) => {
    if (changeQueue.some((c) => c.id === o.id)) return;
    onQueueChange([
      {
        id: o.id,
        skill: o.skill,
        title: o.title,
        rationale: o.rationale,
        created_at: new Date().toISOString(),
        status: "queued",
      },
      ...changeQueue,
    ]);
  };

  const allMemories = [...snapshot.decay.kept, ...snapshot.decay.evicted];
  const filteredCasebook = shelf === "all" ? snapshot.casebook : snapshot.casebook.filter((c) => c.shelf === shelf);

  return (
    <div className="space-y-8 motion-fade">
      <header className="space-y-1">
        <div className="text-[11px] font-mono-num uppercase tracking-[0.14em] text-[var(--ink-faint)]">
          Living Immune System · Read-Only Skill Guard
        </div>
        <h1 className="font-display text-4xl font-medium">Radar & Memory</h1>
        <p className="text-sm text-[var(--ink-muted)] max-w-2xl">
          Collaborative Opportunity Radar, exponential half-life memory forgetting, model-shift capability absorption watch, contextual variants, and the phase casebook.
        </p>
      </header>

      {/* Opportunity Radar */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
        <h2 className="font-display text-2xl font-medium">Opportunity Radar ({visibleOpps.length})</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {visibleOpps.map((o) => (
            <div key={o.id} className="border paper-rule rounded-lg p-4 flex flex-col justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center justify-between text-[11px] font-mono-num text-[var(--ink-faint)]">
                  <span>{o.kind} · {o.skill}</span>
                  <span>{o.impact} impact / {o.effort} effort</span>
                </div>
                <div className="font-medium text-sm text-[var(--ink)]">{o.title}</div>
                <p className="text-xs text-[var(--ink-muted)]">{o.rationale}</p>
              </div>
              <div className="flex items-center justify-between text-xs pt-2 border-t paper-rule">
                <button type="button" onClick={() => queueOpp(o)} className="text-[var(--accent)] font-medium inline-flex items-center gap-1 cursor-pointer">
                  <Plus className="w-3.5 h-3.5" /> Queue packet
                </button>
                <button type="button" onClick={() => onDismiss(o.id)} className="text-[var(--ink-faint)] hover:text-[var(--ink)] inline-flex items-center gap-1 cursor-pointer">
                  <X className="w-3.5 h-3.5" /> Dismiss
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Smart Active Forgetting + Model-Shift Drift Watch */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 className="font-display text-2xl font-medium">Smart Active Forgetting</h2>
              <p className="text-xs text-[var(--ink-muted)]">
                <code>effective = confidence × 0.5^(age / ttl)</code> · evict &lt; 0.15 or contra ≥ 2
              </p>
            </div>
            <label className="text-xs font-mono-num flex items-center gap-2">
              <span>+{simDays}d</span>
              <input type="range" min={0} max={240} step={15} value={simDays} onChange={(e) => setSimDays(Number(e.target.value))} />
            </label>
          </div>
          <div className="space-y-2.5 text-xs">
            {allMemories.map((m) => {
              const sim = computeDecayedConfidence(m.confidence, m.age_days + simDays, m.ttl_days);
              const evictedByContra = m.contra >= 2;
              const isEvicted = evictedByContra || sim.evicted;
              return (
                <div key={m.id} className={`border rounded-lg p-3 space-y-1.5 ${isEvicted ? "border-[var(--fail)]/40 bg-[var(--fail-soft)]/35" : "paper-rule"}`}>
                  <div className="flex justify-between gap-2 font-mono-num text-[11px]">
                    <span>{m.skill} · TTL {m.ttl_days}d · age {Math.round(m.age_days + simDays)}d</span>
                    <span className={isEvicted ? "text-[var(--fail)] font-semibold" : "text-[var(--pass)]"}>
                      {evictedByContra ? "EVICT (contra=2)" : sim.evicted ? `DECAYED (${sim.effective})` : `KEEP (${sim.effective})`}
                    </span>
                  </div>
                  <p className="text-[var(--ink-muted)]">{m.text}</p>
                </div>
              );
            })}
          </div>
        </div>

        <div className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
          <div>
            <h2 className="font-display text-2xl font-medium">Model-Shift Drift Watch</h2>
            <p className="text-xs text-[var(--ink-muted)]">
              Detects when newer base models absorb a phase unaided. Estimated savings: <strong className="font-mono-num text-[var(--pass)]">{snapshot.drift.estimated_tokens_saved_per_turn} tok/turn</strong>.
            </p>
          </div>
          <div className="space-y-3 text-xs">
            {snapshot.drift.assessments.map((a) => (
              <div key={a.phase_id} className="border paper-rule rounded-lg p-3.5 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono-num font-semibold text-[var(--ink)]">{a.phase_id}</span>
                  <span className={`font-mono-num text-[11px] font-medium ${a.status === "PRUNE_ABSORBED" ? "text-[var(--warn)]" : "text-[var(--pass)]"}`}>
                    {a.status}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 font-mono-num text-[11px] text-[var(--ink-muted)]">
                  <div>A0: {a.a0_then.toFixed(2)} → {a.a0_now.toFixed(2)} (+{a.a0_gain.toFixed(2)})</div>
                  <div>Lift: {a.lift_then.toFixed(2)} → {a.lift_now.toFixed(2)}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Contextual Variants & Phase Casebook (tucked cleanly for calm mobile reading) */}
      <div className="space-y-3">
        <details className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 sm:p-6">
          <summary className="cursor-pointer font-display text-2xl font-medium select-none">
            Contextual Variants ({snapshot.variants.length})
          </summary>
          <div className="mt-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
            {snapshot.variants.map((v) => (
              <div key={v.id} className="border paper-rule rounded-lg p-4 space-y-2">
                <div className="font-mono-num text-[11px] uppercase text-[var(--accent)]">{v.scope} · {v.skill}</div>
                <div className="font-medium text-[var(--ink)]">{v.rule}</div>
                <div className="text-[var(--ink-muted)]"><strong>Applies:</strong> {v.applies_when}</div>
                <div className="text-[var(--warn)]"><strong>Breaks:</strong> {v.breaks_when}</div>
              </div>
            ))}
          </div>
        </details>

        <details className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 sm:p-6">
          <summary className="cursor-pointer font-display text-2xl font-medium select-none">
            Phase Casebook ({snapshot.casebook.length}) &amp; Change Queue ({changeQueue.length})
          </summary>
          <div className="mt-4 grid grid-cols-1 lg:grid-cols-5 gap-6">
            <div className="lg:col-span-3 space-y-4">
              <div className="flex flex-wrap gap-1.5 text-xs">
                {["all", "failure", "stagnant", "success", "idea"].map((s) => (
                  <button key={s} type="button" onClick={() => setShelf(s)} className={`min-h-[34px] px-3 rounded-md cursor-pointer ${shelf === s ? "bg-[var(--ink)] text-[var(--surface)]" : "border paper-rule text-[var(--ink-muted)]"}`}>
                    {s}
                  </button>
                ))}
              </div>
              <ul className="divide-y divide-[var(--border-soft)] text-xs">
                {filteredCasebook.map((c) => (
                  <li key={c.id} className="py-3 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-medium text-[var(--ink)]">{c.title}</div>
                      <div className="font-mono-num text-[var(--ink-faint)]">{c.shelf} · {c.skill} · {c.phase} · {c.source}</div>
                    </div>
                    {c.delta !== null && (
                      <span className={`font-mono-num font-semibold shrink-0 ${c.delta >= 0 ? "text-[var(--pass)]" : "text-[var(--fail)]"}`}>
                        {c.delta > 0 ? `+${c.delta}` : c.delta}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </div>

            <div className="lg:col-span-2 space-y-3 border-t lg:border-t-0 lg:border-l paper-rule pt-4 lg:pt-0 lg:pl-5">
              <h3 className="font-display text-xl font-medium">Change Queue ({changeQueue.length})</h3>
              {changeQueue.length === 0 ? (
                <p className="text-xs text-[var(--ink-muted)] py-4">
                  Queue items from Opportunity Radar above to stage review packets without mutating <code className="font-mono-num">chamuyo/</code>.
                </p>
              ) : (
                <ul className="space-y-2.5 text-xs">
                  {changeQueue.map((c) => (
                    <li key={c.id} className="border paper-rule rounded-lg p-3 space-y-1.5">
                      <div className="flex justify-between gap-2">
                        <strong className="text-[var(--ink)]">{c.title}</strong>
                        <button type="button" onClick={() => onQueueChange(changeQueue.filter((x) => x.id !== c.id))} aria-label="Remove item" className="text-[var(--ink-faint)] hover:text-[var(--fail)] cursor-pointer">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                      <div className="font-mono-num text-[var(--ink-faint)] flex items-center justify-between">
                        <span>{c.skill}</span>
                        <button
                          type="button"
                          onClick={() => onQueueChange(changeQueue.map((x) => (x.id === c.id ? { ...x, status: x.status === "ready" ? "queued" : "ready" } : x)))}
                          className="text-[var(--pass)] inline-flex items-center gap-1 cursor-pointer"
                        >
                          <Check className="w-3 h-3" /> {c.status}
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </details>
      </div>
    </div>
  );
}
