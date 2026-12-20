import { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, Cpu, Play, RefreshCw, ShieldAlert, Sparkles } from "lucide-react";
import { getCurrentAccessToken } from "../lib/amplifyDb";
import type { RuntimeCapabilities } from "../lib/runtimeProbe";
import type { CrossModelLiveRun, CrossModelOutputRow, Snapshot } from "../lib/types";

interface Props {
  snapshot: Snapshot;
  runtime?: RuntimeCapabilities;
  fixedSkill?: string;
}

function StatusBadge({ status }: { status: string }) {
  if (status === "live" || status === "executed") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono-num font-semibold bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0]">
        <CheckCircle2 className="w-3 h-3" /> LIVE
      </span>
    );
  }
  if (status === "blocked_use_case_form") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono-num font-semibold bg-[#fffbeb] text-[#b45309] border border-[#fde68a]">
        <AlertTriangle className="w-3 h-3" /> USE-CASE FORM
      </span>
    );
  }
  if (status === "blocked_aws_account") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono-num font-semibold bg-[#fef2f2] text-[#b91c1c] border border-[#fecaca]">
        <ShieldAlert className="w-3 h-3" /> AWS ACCOUNT BLOCKED
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono-num font-semibold bg-[var(--bg)] text-[var(--ink-muted)] border border-[var(--border)]">
      {status.toUpperCase()}
    </span>
  );
}

function OutputCard({ row }: { row: CrossModelOutputRow }) {
  const [expanded, setExpanded] = useState(false);
  const isLive = row.status === "executed";
  const ev = row.evaluation;

  return (
    <div
      className={`rounded-xl border p-4 flex flex-col justify-between gap-3 ${
        isLive ? "border-[var(--border)] bg-[var(--bg)]" : "border-dashed border-amber-500/50 bg-[var(--bg)]/60"
      }`}
    >
      <div className="space-y-2.5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className="text-xs font-semibold text-[var(--ink)]">{row.display_name}</span>
              <StatusBadge status={row.status} />
            </div>
            <div className="text-[10.5px] font-mono-num text-[var(--ink-faint)] mt-0.5 break-all">
              {row.model_id ?? "unassigned"} · {row.transport ?? "bedrock"}
            </div>
          </div>
          {isLive && ev && (
            <div className="text-right shrink-0">
              <div
                className={`font-mono-num text-sm font-bold ${
                  ev.passed ? "text-[var(--pass)]" : ev.veto_fired ? "text-[var(--fail)]" : "text-[var(--warn)]"
                }`}
              >
                {Math.round(ev.score * 100)}/100
              </div>
              <div className="text-[10px] font-mono-num text-[var(--ink-faint)]">
                {ev.veto_fired ? "Tier-1 veto" : ev.passed ? "Pass" : "Warn"}
              </div>
            </div>
          )}
        </div>

        {isLive ? (
          <>
            {/* Score & Telemetry Chips */}
            <div className="flex flex-wrap gap-1.5 text-[10.5px] font-mono-num">
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[var(--surface)] border border-[var(--border)] text-[var(--ink-muted)]">
                <Clock className="w-3 h-3" /> {(row.latency_ms / 1000).toFixed(1)}s
              </span>
              {row.usage?.total_tokens != null && (
                <span className="px-2 py-0.5 rounded bg-[var(--surface)] border border-[var(--border)] text-[var(--ink-muted)]">
                  {row.usage.total_tokens} tok
                </span>
              )}
              {ev && (
                <>
                  <span
                    className={`px-2 py-0.5 rounded border ${
                      ev.chat_friction_passed
                        ? "bg-[#ecfdf5] text-[#047857] border-[#a7f3d0]"
                        : "bg-[#fef2f2] text-[#b91c1c] border-[#fecaca]"
                    }`}
                  >
                    Friction: {ev.chat_friction_passed ? "clean" : "flag"}
                  </span>
                  <span
                    className={`px-2 py-0.5 rounded border ${
                      ev.artifact_guards_ok
                        ? "bg-[#ecfdf5] text-[#047857] border-[#a7f3d0]"
                        : "bg-[#fef2f2] text-[#b91c1c] border-[#fecaca]"
                    }`}
                  >
                    Guards: {ev.artifact_guards_ok ? "ok" : ev.artifact_defects.join(", ")}
                  </span>
                </>
              )}
            </div>

            {ev && ev.failed_ids.length > 0 && (
              <div className="text-[11px] font-mono-num text-[var(--warn)]">
                Failed checks: {ev.failed_ids.join(", ")}
              </div>
            )}

            {/* Actual Model Output Text */}
            <div className="relative">
              <pre
                className={`p-3 rounded-lg bg-[var(--surface)] border border-[var(--border)] text-[11.5px] leading-relaxed whitespace-pre-wrap font-sans text-[var(--ink)] overflow-y-auto ${
                  expanded ? "max-h-[560px]" : "max-h-[220px]"
                }`}
              >
                {row.output_text || "(empty output — model hit token ceiling during reasoning)"}
              </pre>
            </div>

            <div className="flex items-center justify-between gap-2 text-[11px]">
              <button
                type="button"
                onClick={() => setExpanded((v) => !v)}
                className="font-mono-num text-[var(--accent)] hover:underline cursor-pointer"
              >
                {expanded ? "Collapse output ↑" : "Expand full output ↓"}
              </button>
              <span className="font-mono-num text-[var(--ink-faint)]">
                {row.output_text.length} chars · {row.finish_reason ?? "done"}
              </span>
            </div>

            {row.reasoning_preview && (
              <details className="text-[11px] border-t paper-rule pt-2">
                <summary className="cursor-pointer font-mono-num text-[var(--ink-faint)]">
                  Model reasoning preview
                </summary>
                <p className="mt-1.5 text-[var(--ink-muted)] whitespace-pre-wrap">{row.reasoning_preview}</p>
              </details>
            )}
          </>
        ) : (
          <div className="space-y-1.5 text-xs">
            <p className="text-[var(--ink-muted)] leading-relaxed">
              {row.remediation || "Model currently blocked on this AWS account."}
            </p>
            {row.error && (
              <details className="text-[10.5px] font-mono-num text-[var(--ink-faint)]">
                <summary className="cursor-pointer">AWS response details</summary>
                <p className="mt-1 break-words">{row.error}</p>
              </details>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export function CrossModelOutputsPanel({ snapshot, runtime, fixedSkill }: Props) {
  const initialRun = snapshot.cross_model_lab?.latest_live_run ?? null;
  const [liveRun, setLiveRun] = useState<CrossModelLiveRun | null>(initialRun);
  const [selectedSkill, setSelectedSkill] = useState<string>(
    fixedSkill || initialRun?.prompt_results?.[0]?.skill || "deslopify"
  );
  const [customPrompt, setCustomPrompt] = useState("");
  const [showBlocked, setShowBlocked] = useState(true);
  const [running, setRunning] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const promptResults = useMemo(() => {
    const all = liveRun?.prompt_results ?? [];
    if (fixedSkill) return all.filter((r) => r.skill === fixedSkill);
    return all;
  }, [liveRun, fixedSkill]);

  const activePromptResult = useMemo(() => {
    if (!promptResults.length) return null;
    return promptResults.find((p) => p.skill === selectedSkill) ?? promptResults[0];
  }, [promptResults, selectedSkill]);

  const visibleOutputs = useMemo(() => {
    const outs = activePromptResult?.outputs ?? [];
    return showBlocked ? outs : outs.filter((o) => o.status === "executed");
  }, [activePromptResult, showBlocked]);

  const runLiveTest = async () => {
    setRunning(true);
    setStatusMsg("Running live cross-model prompt test across Bedrock Mantle & Converse…");
    try {
      const targetSkill = fixedSkill || selectedSkill || "all";
      // 1. Prefer local Python bridge if active (runs full compiled skill + all transports, zero JWT friction)
      if (runtime?.bridge_url) {
        const resp = await fetch(`${runtime.bridge_url.replace(/\/+$/, "")}/api/cross-model/run`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            skill: targetSkill,
            prompt: customPrompt.trim() || undefined,
            max_tokens: 1800,
          }),
        });
        const data = (await resp.json()) as { ok?: boolean; live_run?: CrossModelLiveRun; error?: string };
        if (!resp.ok || !data.ok || !data.live_run) throw new Error(data.error || `HTTP ${resp.status}`);
        setLiveRun(data.live_run);
        if (data.live_run.prompt_results[0]) setSelectedSkill(data.live_run.prompt_results[0].skill);
        setStatusMsg(`Finished live local-bridge run: ${data.live_run.paid_calls_executed} model call(s) succeeded.`);
        return;
      }

      // 2. Otherwise use Amplify same-origin /api/cross-model/run if signed in
      const jwt = await getCurrentAccessToken();
      if (!jwt) {
        setStatusMsg(
          "Viewing latest persisted live Bedrock run. Start local bridge (`serve-bridge`) or sign in under Vault to trigger a fresh live test from the browser."
        );
        return;
      }
      const promptToSend = customPrompt.trim() || activePromptResult?.prompt || "";
      if (promptToSend.length < 4) {
        setStatusMsg("Enter a prompt to test across models.");
        return;
      }
      const skillMeta = snapshot.catalog.skills.find((s) => s.name === targetSkill);
      const resp = await fetch("/api/cross-model/run", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${jwt}` },
        body: JSON.stringify({
          skill: targetSkill,
          prompt: promptToSend,
          system_prompt: skillMeta?.skill_md ?? snapshot.catalog.core.skill_md,
          max_tokens: 1600,
        }),
      });
      const data = (await resp.json()) as { ok?: boolean; live_run?: CrossModelLiveRun; error?: string };
      if (!resp.ok || !data.ok || !data.live_run) throw new Error(data.error || `HTTP ${resp.status}`);
      setLiveRun(data.live_run);
      setStatusMsg(`Finished live Amplify Bedrock run: ${data.live_run.paid_calls_executed} live model output(s).`);
    } catch (err) {
      setStatusMsg(`Live run error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setRunning(false);
    }
  };

  return (
    <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-5">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-[11px] font-mono-num uppercase tracking-[0.1em] text-[var(--accent)]">
            <Cpu className="w-3.5 h-3.5" />
            <span>
              Cross-Model Prompt Outputs · Auto-Remote Enabled · {liveRun?.region ?? snapshot.cross_model_lab?.region ?? "us-east-1"}
            </span>
          </div>
          <h2 className="font-display text-2xl font-medium text-[var(--ink)]">
            {fixedSkill ? `Model Outputs for ${fixedSkill}` : "Claude × OpenAI × Ergo × Bedrock Mantle Outputs"}
          </h2>
          <p className="text-xs text-[var(--ink-muted)]">
            Real Turn-1 prompt outputs executed against AWS Bedrock Mantle &amp; Converse, graded with CheckEval, Chat Friction Gate, Artifact Guards, and skill verifiers.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {liveRun && (
            <span className="text-[11px] font-mono-num px-2.5 py-1 rounded-full bg-[var(--bg)] border border-[var(--border)] text-[var(--ink-muted)]">
              {liveRun.paid_calls_executed} live calls · {liveRun.live_slot_count} active / {liveRun.blocked_slot_count} blocked
            </span>
          )}
          <label className="inline-flex items-center gap-1.5 text-xs text-[var(--ink-muted)] cursor-pointer select-none">
            <input type="checkbox" checked={showBlocked} onChange={(e) => setShowBlocked(e.target.checked)} />
            Show blocked slots (Claude / Ergo)
          </label>
        </div>
      </div>

      {/* Live Access & Leaderboard Strip */}
      {liveRun && liveRun.leaderboard.length > 0 && !fixedSkill && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
          {liveRun.leaderboard.map((row) => {
            const isLive = row.status === "live";
            return (
              <div
                key={row.slot_id}
                className={`rounded-lg border p-3 space-y-1.5 ${
                  isLive ? "border-[var(--border)] bg-[var(--bg)]" : "border-dashed border-amber-500/50 bg-[var(--bg)]/60"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[var(--ink)] truncate">{row.display_name}</span>
                  <StatusBadge status={row.status} />
                </div>
                <div className="text-[10.5px] font-mono-num text-[var(--ink-faint)] truncate">
                  {row.model_id ?? "—"}
                </div>
                {isLive ? (
                  <div className="flex items-center justify-between text-[11px] font-mono-num pt-1 border-t paper-rule">
                    <span className="text-[var(--pass)] font-semibold">
                      Avg {row.avg_score != null ? Math.round(row.avg_score * 100) : "—"}/100 ({row.passed_count}/{row.executed_count} pass)
                    </span>
                    <span className="text-[var(--ink-muted)]">
                      {row.avg_latency_ms != null ? `${(row.avg_latency_ms / 1000).toFixed(1)}s` : ""}
                    </span>
                  </div>
                ) : (
                  <div className="text-[11px] text-[var(--ink-muted)] leading-snug pt-1 border-t paper-rule">
                    {row.remediation}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Skill Prompt Selector + Live Trigger Bar */}
      <div className="flex flex-col md:flex-row gap-2.5 items-stretch md:items-center justify-between bg-[var(--bg)] border border-[var(--border)] rounded-xl p-3">
        {!fixedSkill && promptResults.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {promptResults.map((pr) => (
              <button
                key={pr.skill}
                type="button"
                onClick={() => setSelectedSkill(pr.skill)}
                className={`px-2.5 py-1.5 rounded-lg text-xs font-mono-num border cursor-pointer transition ${
                  pr.skill === activePromptResult?.skill
                    ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]"
                    : "border-[var(--border)] bg-[var(--surface)] text-[var(--ink-muted)] hover:border-[var(--ink)]"
                }`}
              >
                {pr.skill}
              </button>
            ))}
          </div>
        )}

        <div className="flex flex-1 gap-2 min-w-0">
          <input
            type="text"
            value={customPrompt}
            onChange={(e) => setCustomPrompt(e.target.value)}
            placeholder={`Optional custom prompt for ${fixedSkill || selectedSkill}…`}
            className="flex-1 min-w-0 min-h-[34px] px-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] text-xs"
          />
          <button
            type="button"
            disabled={running}
            onClick={() => void runLiveTest()}
            className="min-h-[34px] px-3.5 rounded-lg bg-[var(--accent)] text-white text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer shrink-0 disabled:opacity-60"
          >
            {running ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            {running ? "Testing…" : "Run Live Test"}
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="text-xs font-mono-num px-3 py-2 rounded-lg bg-[var(--accent-soft)]/50 border border-[var(--accent)]/30 text-[var(--ink)]">
          {statusMsg}
        </div>
      )}

      {/* Active Prompt Display + Side-by-Side Tested Outputs */}
      {activePromptResult ? (
        <div className="space-y-3">
          <div className="rounded-lg border paper-rule bg-[var(--bg)] p-3.5 space-y-1">
            <div className="flex flex-wrap items-center justify-between gap-2 text-[10.5px] font-mono-num text-[var(--ink-faint)]">
              <span className="inline-flex items-center gap-1 text-[var(--accent)] font-semibold">
                <Sparkles className="w-3 h-3" /> TESTED PROMPT ({activePromptResult.skill} · {activePromptResult.case_name})
              </span>
              {liveRun?.generated_at && <span>Tested {liveRun.generated_at.slice(0, 19).replace("T", " ")} UTC</span>}
            </div>
            <p className="text-xs sm:text-sm font-medium text-[var(--ink)]">{activePromptResult.prompt}</p>
            {activePromptResult.phases.length > 0 && (
              <div className="text-[10.5px] font-mono-num text-[var(--ink-faint)]">
                Compiled phases: {activePromptResult.phases.join(" · ")}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3.5">
            {visibleOutputs.map((row) => (
              <OutputCard key={`${activePromptResult.skill}-${row.slot_id}`} row={row} />
            ))}
          </div>
        </div>
      ) : (
        <div className="rounded-lg border border-dashed border-[var(--border)] p-6 text-center text-xs text-[var(--ink-muted)] space-y-2">
          <p>No live cross-model prompt outputs persisted yet for this skill.</p>
          <p className="font-mono-num text-[11px]">
            Run: <code>cd chamuyador/runner &amp;&amp; .venv/bin/python -m chamuyador.cli cross-model-lab</code>
          </p>
        </div>
      )}
    </section>
  );
}
