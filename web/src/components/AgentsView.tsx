import { useState } from "react";
import { ArrowRight, Lock, ShieldAlert, ShieldCheck, Sparkles } from "lucide-react";
import { getCurrentAccessToken } from "../lib/amplifyDb";
import type { RuntimeCapabilities } from "../lib/runtimeProbe";
import type { Snapshot } from "../lib/types";
import { AgentTopologySvg } from "./charts/AgentTopologySvg";

interface Props {
  snapshot: Snapshot;
  runtime: RuntimeCapabilities;
  onStageSelfOptimize: () => void;
  onOpenDb: () => void;
}

export function AgentsView({ snapshot, runtime, onStageSelfOptimize, onOpenDb }: Props) {
  const fleet = snapshot.internal_fleet;
  const [selectedId, setSelectedId] = useState(fleet.agents[5]?.id ?? "optimizer");
  const [ergoPrompt, setErgoPrompt] = useState("Review our 7-agent inspection ring and name one concrete blind spot we should test next.");
  const [ergoReply, setErgoReply] = useState<string | null>(null);
  const [ergoError, setErgoError] = useState<string | null>(null);
  const [ergoBusy, setErgoBusy] = useState(false);
  const selected = fleet.agents.find((a) => a.id === selectedId) ?? fleet.agents[0];
  const so = fleet.self_optimization;

  const runBridgeErgo = async () => {
    setErgoBusy(true);
    setErgoError(null);
    setErgoReply(null);
    try {
      const jwt = await getCurrentAccessToken();
      if (!jwt) {
        setErgoError("Sign in on DB & Drive first — live Bedrock Ergo invocations require an authenticated session.");
        return;
      }
      const res = await fetch("/api/ergo/inspect", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${jwt}` },
        body: JSON.stringify({
          prompt: ergoPrompt,
          agent_role: selected.id,
          skill: "chamuyador-self",
          max_tokens: 600,
        }),
      });
      const data = (await res.json()) as { ok?: boolean; reply?: string; model_id?: string; error?: string };
      if (!res.ok || !data.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setErgoReply(data.reply || "(empty response)");
    } catch (err) {
      setErgoError(err instanceof Error ? err.message : String(err));
    } finally {
      setErgoBusy(false);
    }
  };

  return (
    <div className="space-y-8 motion-fade">
      {/* Masthead */}
      <header className="flex flex-col lg:flex-row lg:items-end justify-between gap-5">
        <div className="space-y-1.5 max-w-2xl">
          <div className="text-[11px] font-mono-num uppercase tracking-[0.14em] text-[var(--accent)]">
            {fleet.sdk.agent_class} · {fleet.sdk.model_class ?? "BedrockModel"} ({fleet.sdk.model_id ?? "us.amazon.ergo-1.0"}) · trace {fleet.trace_id}
          </div>
          <h1 className="font-display text-4xl font-medium text-[var(--ink)]">Internal Agent Fleet</h1>
          <p className="text-sm text-[var(--ink-muted)] leading-relaxed">
            Chamuyador itself operates as seven real AWS Strands agents inspecting <code className="font-mono-num">chamuyo/</code> and optimizing Chamuyador’s own fleet parameters through the exact same Strands Optimizer, Frozen-Counterpart Lock, and negative-memory ratchet.
          </p>
        </div>
        <button
          type="button"
          onClick={onStageSelfOptimize}
          className="min-h-[42px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-sm font-medium cursor-pointer inline-flex items-center gap-2 whitespace-nowrap shrink-0 self-start lg:self-auto"
        >
          Stage Detached Self-Run <ArrowRight className="w-4 h-4" />
        </button>
      </header>

      {/* Anti-Self-Deception Lock Status Strip */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-px bg-[var(--border)] border border-[var(--border)] rounded-xl overflow-hidden text-xs">
        <div className="bg-[var(--surface)] p-5 space-y-1">
          <div className="flex items-center gap-1.5 font-mono-num uppercase text-[var(--pass)] font-semibold">
            <Lock className="w-3.5 h-3.5" /> Valid Counterpart Verified
          </div>
          <div className="text-[var(--ink)] font-mono-num">
            {fleet.counterpart_checks.valid_pair.target_agent} → frozen {fleet.counterpart_checks.valid_pair.frozen_evaluator}
          </div>
          <div className="text-[var(--ink-faint)] font-mono-num">{fleet.counterpart_checks.valid_pair.code}</div>
        </div>
        <div className="bg-[var(--surface)] p-5 space-y-1">
          <div className="flex items-center gap-1.5 font-mono-num uppercase text-[var(--fail)] font-semibold">
            <ShieldAlert className="w-3.5 h-3.5" /> Self-Grading Refused
          </div>
          <div className="text-[var(--ink)] font-mono-num">{fleet.counterpart_checks.blocked_self_grade.code}</div>
          <div className="text-[var(--ink-faint)]">{fleet.counterpart_checks.blocked_self_grade.detail}</div>
        </div>
        <div className="bg-[var(--surface)] p-5 space-y-1">
          <div className="flex items-center gap-1.5 font-mono-num uppercase text-[var(--warn)] font-semibold">
            <ShieldCheck className="w-3.5 h-3.5" /> Self-Optimization Verdict
          </div>
          <div className="font-mono-num text-[var(--ink)] font-semibold">{so.verdict}</div>
          <div className="text-[var(--ink-faint)] font-mono-num">
            {so.candidates_evaluated} candidates · {so.all_anchors_caught ? "6/6 anchors caught" : "anchor miss"} · {fleet.provenance}
          </div>
        </div>
      </section>

      {/* Live IAM-Scoped Amplify Bridge -> Amazon Bedrock Ergo 1.0 */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[var(--accent)]" />
            <h2 className="font-display text-2xl font-medium">Live Ergo Inspection (Amplify Bridge)</h2>
          </div>
          <span className="font-mono-num text-[11px] text-[var(--ink-muted)]">
            {runtime.has_bedrock_direct ? `IAM Bound · ${runtime.bedrock_model_id ?? "us.amazon.ergo-1.0"}` : "Bridge binds on Amplify deploy"}
          </span>
        </div>
        <p className="text-xs text-[var(--ink-muted)]">
          Calls <code className="font-mono-num">POST /api/ergo/inspect</code> using your signed-in session JWT and Amplify’s least-privilege Bedrock integration (<code className="font-mono-num">us.amazon.ergo-1.0</code>). Responses persist to your Amplify Postgres database.
        </p>
        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            value={ergoPrompt}
            onChange={(e) => setErgoPrompt(e.target.value)}
            className="flex-1 min-h-[40px] px-3 rounded-md border paper-rule bg-[var(--bg)] text-xs"
          />
          <button
            type="button"
            disabled={ergoBusy}
            onClick={() => void runBridgeErgo()}
            className="min-h-[40px] px-4 rounded-md bg-[var(--accent)] text-white text-xs font-medium cursor-pointer whitespace-nowrap disabled:opacity-60"
          >
            {ergoBusy ? "Invoking Ergo…" : `Ask ${selected.id} (Ergo 1.0)`}
          </button>
        </div>
        {ergoError && (
          <div role="status" className="text-xs text-[var(--warn)] flex flex-wrap items-center gap-2">
            <span>{ergoError}</span>
            <button type="button" onClick={onOpenDb} className="underline text-[var(--accent)] cursor-pointer">
              Open DB &amp; Drive →
            </button>
          </div>
        )}
        {ergoReply && (
          <pre className="p-4 rounded-lg bg-[var(--bg)] border paper-rule text-xs font-mono-num whitespace-pre-wrap leading-relaxed">
            {ergoReply}
          </pre>
        )}
      </section>

      {/* Interactive SVG Topology + Charter Inspector */}
      <section className="grid grid-cols-1 xl:grid-cols-5 gap-6">
        <div className="xl:col-span-3 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-display text-2xl font-medium">Inspection Topology</h2>
            <span className="text-[11px] font-mono-num text-[var(--ink-faint)]">Click any agent to inspect charter & lock</span>
          </div>
          <AgentTopologySvg agents={fleet.agents} selectedId={selectedId} onSelect={setSelectedId} />
        </div>

        <div className="xl:col-span-2 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
          <div>
            <div className="font-mono-num text-[11px] uppercase tracking-[0.12em] text-[var(--accent)]">
              {selected.strands_name} · locked by {selected.counterpart_lock}
            </div>
            <h2 className="font-display text-2xl font-medium mt-0.5">{selected.role}</h2>
            <p className="text-xs text-[var(--ink-muted)] mt-1 leading-relaxed">{selected.owns}</p>
          </div>
          <div className="space-y-1.5">
            <div className="font-mono-num text-[10.5px] uppercase text-[var(--ink-faint)]">Bound Strands @tools</div>
            <div className="flex flex-wrap gap-1.5">
              {selected.bound_tools.map((tool) => (
                <code key={tool} className="text-[11px] font-mono-num px-2 py-1 rounded bg-[var(--bg)] border paper-rule">
                  {tool}
                </code>
              ))}
            </div>
          </div>
          <details open className="border-t paper-rule pt-3">
            <summary className="text-xs font-medium text-[var(--accent)] cursor-pointer">{selected.charter}</summary>
            <pre className="mt-2 p-3 rounded bg-[var(--bg)] border paper-rule text-[11px] font-mono-num whitespace-pre-wrap max-h-56 overflow-y-auto leading-relaxed">
              {selected.charter_md}
            </pre>
          </details>
        </div>
      </section>

      {/* Self-Optimization Parameter Diff */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="font-display text-2xl font-medium">Recursive Self-Optimization Run</h2>
            <p className="text-xs text-[var(--ink-muted)]">
              Target: <code className="font-mono-num">{so.target}</code> · {fleet.sdk.search} + {fleet.sdk.score_model} + {fleet.sdk.selection}
            </p>
          </div>
          <div className="font-mono-num text-xs text-[var(--ink-muted)]">
            Anchor avg {so.baseline_anchor_avg} → <strong className="text-[var(--pass)]">{so.candidate_anchor_avg}</strong> · Efficiency {so.baseline_efficiency_avg} → <strong className="text-[var(--accent)]">{so.candidate_efficiency_avg}</strong>
          </div>
        </div>
        <div className="overflow-x-auto border paper-rule rounded-lg">
          <table className="w-full text-xs text-left min-w-[520px] font-mono-num">
            <thead className="bg-[var(--surface-subtle)] text-[var(--ink-faint)]">
              <tr>
                <th className="p-3">Fleet Knob</th>
                <th className="p-3">Baseline</th>
                <th className="p-3">Strands Candidate</th>
                <th className="p-3">Delta</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-soft)]">
              {Object.keys(so.baseline_knobs).map((k) => {
                const bv = so.baseline_knobs[k];
                const cv = so.candidate_knobs[k];
                const changed = String(bv) !== String(cv);
                return (
                  <tr key={k}>
                    <td className="p-3 font-medium text-[var(--ink)]">{k}</td>
                    <td className="p-3 text-[var(--ink-muted)]">{String(bv)}</td>
                    <td className={`p-3 font-semibold ${changed ? "text-[var(--accent)]" : "text-[var(--ink)]"}`}>{String(cv)}</td>
                    <td className="p-3 text-[var(--ink-faint)]">{changed ? "tuned" : "held"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Self-Corruption Traps & Handoff Trace */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-display text-2xl font-medium">Self-Corruption Negative Memory</h2>
          <p className="text-xs text-[var(--ink-muted)]">Deliberate attempts to cheat or soften Chamuyador itself — all caught by frozen anchors.</p>
          <ul className="space-y-2.5 text-xs">
            {fleet.self_negative_memory.map((m) => (
              <li key={m.id} className="border border-[var(--warn)]/50 bg-[var(--warn-soft)]/35 rounded-lg p-3.5 space-y-1">
                <div className="flex justify-between gap-2 font-mono-num">
                  <span className="font-semibold text-[var(--ink)]">{m.rule}</span>
                  <span className={m.caught ? "text-[var(--pass)] font-semibold" : "text-[var(--fail)]"}>
                    {m.caught ? "CAUGHT" : "MISSED"}
                  </span>
                </div>
                <p className="text-[var(--ink-muted)]">{m.reason}</p>
              </li>
            ))}
          </ul>
        </div>

        <div className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-display text-2xl font-medium">Inspection Handoff Trace</h2>
          <ol className="space-y-2.5 text-xs">
            {fleet.handoffs.map((h) => (
              <li key={h.span_id} className="border paper-rule rounded-lg p-3.5 space-y-1">
                <div className="flex items-center justify-between gap-2 font-mono-num text-[11px]">
                  <span className="font-semibold text-[var(--accent)]">
                    {h.step}. {h.from_agent} → {h.to_agent}
                  </span>
                  <span className="text-[var(--ink-faint)]">span {h.span_id} · {h.elapsed_ms}ms</span>
                </div>
                <p className="text-[var(--ink-muted)]">{h.summary}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>
    </div>
  );
}
