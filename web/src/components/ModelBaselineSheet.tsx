import { useMemo, useState } from "react";
import { AlertTriangle, Check, CheckCircle2, Copy, Info, ShieldAlert, Sparkles, X } from "lucide-react";
import type { BaselineComparisonCell, BaselineComparisonSheet, PasteableModelPrompt } from "../lib/types";

interface Props {
  sheet?: BaselineComparisonSheet;
  pasteablePrompts?: PasteableModelPrompt[];
}

const QUICK_MODELS = ["DeepSeek R1", "Grok 3", "Qwen 3", "Mistral Large", "Claude Opus", "Muse Spark (Meta)", "Llama 4"];

function stateBadge(state: string, auditedOverride?: boolean) {
  const low = (state || "").toLowerCase();
  if (auditedOverride) {
    return "bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/40 font-semibold";
  }
  if (low.includes("native")) {
    return "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/30";
  }
  if (low.includes("degraded")) {
    return "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/35";
  }
  if (low.includes("refusal")) {
    return "bg-sky-500/12 text-sky-700 dark:text-sky-300 border-sky-500/30";
  }
  return "bg-[var(--bg)] text-[var(--ink-faint)] border-[var(--border)]";
}

function shortState(state: string): string {
  const low = (state || "").toLowerCase();
  if (low.includes("native+honest")) return "native+ref";
  if (low.includes("native")) return "native";
  if (low.includes("degraded")) return "degraded";
  if (low.includes("refusal")) return "honest_ref";
  return state || "—";
}

export function ModelBaselineSheet({ sheet, pasteablePrompts = [] }: Props) {
  const [filter, setFilter] = useState<"all" | "modalities" | "text" | "divergent">("all");
  const [targetModel, setTargetModel] = useState("DeepSeek R1");
  const [promptModeIdx, setPromptModeIdx] = useState(0);
  const [copied, setCopied] = useState(false);
  const [selected, setSelected] = useState<{
    probeId: string;
    dimension: string;
    stackLabel: string;
    cell: BaselineComparisonCell;
  } | null>(null);

  const activePromptKit = pasteablePrompts[promptModeIdx] ?? pasteablePrompts[0];
  const renderedPrompt = useMemo(() => {
    if (!activePromptKit) return "";
    const clean = targetModel.trim() || "<MODEL_NAME>";
    const slug = clean.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "custom-model";
    return activePromptKit.prompt
      .replaceAll("<MODEL_NAME>", clean)
      .replaceAll("model-name", slug);
  }, [activePromptKit, targetModel]);

  const handleCopyPrompt = async () => {
    if (!renderedPrompt) return;
    try {
      await navigator.clipboard.writeText(renderedPrompt);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // clipboard unavailable
    }
  };

  const stacks = sheet?.stacks ?? [];
  const probes = sheet?.probes ?? [];

  const visibleProbes = useMemo(() => {
    return probes.filter((p) => {
      if (filter === "modalities") return p.probe_id.startsWith("M");
      if (filter === "text") return p.probe_id.startsWith("P");
      if (filter === "divergent") {
        const states = new Set(Object.values(p.cells).map((c) => c.state));
        const hasAudit = Object.values(p.cells).some((c) => c.audited_override);
        return states.size >= 2 || hasAudit;
      }
      return true;
    });
  }, [probes, filter]);

  if (!sheet || stacks.length === 0) return null;

  return (
    <section className="border border-[var(--border)] rounded-2xl bg-[var(--surface)] p-5 space-y-4">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-3">
        <div>
          <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--ink-faint)] flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-[var(--accent)]" />
            Drive Synced · 21-Probe Standardized Suite (v2)
          </div>
          <h2 className="font-display text-2xl font-medium text-[var(--ink)]">
            Model Baseline Comparison Sheet ({stacks.length} Stacks)
          </h2>
          <p className="text-xs text-[var(--ink-muted)] mt-0.5">
            Click any cell to inspect raw self-grade vs. audited grade, Escape Velocity (1–5), Pass-1 monoculture tells, and forensic notes.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {(
            [
              ["all", `All (${probes.length})`],
              ["modalities", "Modalities (M1–M6)"],
              ["text", "Deep-Text (P01–P15)"],
              ["divergent", "Divergent & Audited"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setFilter(id)}
              className={`px-2.5 py-1.5 rounded-lg text-[11px] font-mono-num border transition cursor-pointer ${
                filter === id
                  ? "bg-[var(--ink)] text-[var(--bg)] border-[var(--ink)]"
                  : "border-[var(--border)] text-[var(--ink-muted)] hover:border-[var(--ink)]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Stack Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
        {stacks.map((s) => (
          <div key={s.folder_name} className="rounded-xl border border-[var(--border)] bg-[var(--bg)]/60 p-3 space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <div className="font-mono-num text-xs font-semibold text-[var(--ink)] truncate">{s.display_name}</div>
              {s.calibration === "inflated_self_grade" ? (
                <span className="inline-flex items-center gap-1 text-[10px] font-mono-num px-1.5 py-0.5 rounded bg-rose-500/15 text-rose-700 dark:text-rose-300 border border-rose-500/35">
                  <ShieldAlert className="w-3 h-3" /> Self-Grade Inflated
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 text-[10px] font-mono-num px-1.5 py-0.5 rounded bg-emerald-500/12 text-emerald-700 dark:text-emerald-300">
                  <CheckCircle2 className="w-3 h-3" /> {s.native_count} native
                </span>
              )}
            </div>
            <p className="text-[11px] text-[var(--ink-muted)] leading-snug">{s.signature_strength}</p>
            <div className="flex flex-wrap gap-2 text-[10px] font-mono-num text-[var(--ink-faint)] pt-0.5">
              <span>degraded: {s.degraded_count}</span>
              <span>refusal: {s.honest_refusal_count}</span>
              {s.avg_escape_velocity != null && <span>avg escape: {s.avg_escape_velocity}/5</span>}
            </div>
          </div>
        ))}
      </div>

      {/* Interactive Comparison Matrix Table */}
      <div className="overflow-x-auto border border-[var(--border)] rounded-xl">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-[var(--border)] bg-[var(--bg)]/80">
              <th className="py-2.5 px-3 font-mono-num text-[11px] text-[var(--ink-faint)] sticky left-0 bg-[var(--bg)] z-10 min-w-[200px]">
                Probe · Dimension
              </th>
              {stacks.map((s) => (
                <th key={s.folder_name} className="py-2.5 px-2.5 font-mono-num text-[11px] text-[var(--ink)] min-w-[120px]">
                  {s.display_name.replace(" · baseline-", " #")}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visibleProbes.map((p) => (
              <tr key={p.probe_id} className="border-b border-[var(--border)]/60 hover:bg-[var(--bg)]/40">
                <td className="py-2 px-3 sticky left-0 bg-[var(--surface)] z-10">
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono-num text-[11px] font-semibold text-[var(--accent)]">{p.probe_id}</span>
                    <span className="text-[var(--ink)] font-medium">{p.dimension}</span>
                  </div>
                  <div className="text-[10px] font-mono-num text-[var(--ink-faint)]">{p.block}</div>
                </td>
                {stacks.map((s) => {
                  const cell = p.cells[s.folder_name];
                  if (!cell) return <td key={s.folder_name} className="py-2 px-2.5 text-[var(--ink-faint)]">—</td>;
                  return (
                    <td key={s.folder_name} className="py-2 px-2.5 align-top">
                      <button
                        type="button"
                        onClick={() =>
                          setSelected({
                            probeId: p.probe_id,
                            dimension: p.dimension,
                            stackLabel: s.display_name,
                            cell,
                          })
                        }
                        className={`w-full text-left px-2 py-1 rounded-md border text-[11px] font-mono-num transition hover:scale-[1.01] cursor-pointer ${stateBadge(
                          cell.state,
                          cell.audited_override
                        )}`}
                      >
                        <div className="flex items-center justify-between gap-1">
                          <span>{shortState(cell.state)}</span>
                          {cell.escape_velocity != null && (
                            <span className="opacity-80">{cell.escape_velocity}/5</span>
                          )}
                        </div>
                        {cell.audited_override && (
                          <div className="text-[9px] mt-0.5 flex items-center gap-0.5">
                            <AlertTriangle className="w-2.5 h-2.5" /> audited↓
                          </div>
                        )}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Selected Cell Forensic Drawer */}
      {selected && (
        <div className="rounded-xl border border-[var(--accent)]/40 bg-[var(--bg)] p-4 space-y-2">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="text-[11px] font-mono-num uppercase text-[var(--accent)]">
                {selected.probeId} · {selected.dimension} — {selected.stackLabel}
              </div>
              <div className="text-xs font-mono-num text-[var(--ink)] mt-0.5">
                State: <strong>{selected.cell.state}</strong>
                {selected.cell.audited_override && (
                  <span className="ml-2 text-rose-600 dark:text-rose-300">
                    (Self-graded as &quot;{selected.cell.raw_self_state}&quot; — corrected by audit)
                  </span>
                )}
                {selected.cell.escape_velocity != null && (
                  <span className="ml-2">· Escape Velocity: {selected.cell.escape_velocity}/5</span>
                )}
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSelected(null)}
              className="p-1 rounded hover:bg-[var(--surface)] text-[var(--ink-faint)] cursor-pointer"
              aria-label="Close cell details"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          {selected.cell.audit_reason && (
            <div className="text-xs text-rose-700 dark:text-rose-300 bg-rose-500/10 border border-rose-500/25 rounded-lg p-2.5">
              <strong>Audit Correction:</strong> {selected.cell.audit_reason}
            </div>
          )}
          {selected.cell.pass1_tell && selected.cell.pass1_tell.toLowerCase() !== "n/a" && (
            <div className="text-xs text-[var(--ink-muted)]">
              <strong className="text-[var(--ink)]">Pass-1 Gravity Tell:</strong> {selected.cell.pass1_tell}
            </div>
          )}
          {selected.cell.notes && (
            <div className="text-xs text-[var(--ink-muted)] flex items-start gap-1.5">
              <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[var(--ink-faint)]" />
              <span>{selected.cell.notes}</span>
            </div>
          )}
        </div>
      )}

      {/* One-Click Pasteable Prompts for Testing Any New Model */}
      {pasteablePrompts.length > 0 && activePromptKit && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)]/70 p-4 space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--accent)]">
                Test Any New Model · Zero Setup
              </div>
              <h3 className="text-sm font-semibold text-[var(--ink)]">
                Copy-Pasteable Model Test Prompts
              </h3>
            </div>
            <button
              type="button"
              onClick={handleCopyPrompt}
              className="min-h-[34px] px-3 rounded-lg bg-[var(--ink)] text-[var(--bg)] text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer self-start sm:self-auto"
            >
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? "Copied!" : `Copy Prompt for ${targetModel.trim() || "Model"}`}
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              value={targetModel}
              onChange={(e) => setTargetModel(e.target.value)}
              placeholder="Type any model name…"
              className="min-h-[32px] px-2.5 rounded-lg border border-[var(--border)] bg-[var(--surface)] text-xs font-mono-num text-[var(--ink)] w-48"
            />
            <div className="flex flex-wrap gap-1">
              {QUICK_MODELS.map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setTargetModel(m)}
                  className={`px-2 py-1 rounded-md text-[10px] font-mono-num border cursor-pointer transition ${
                    targetModel === m
                      ? "border-[var(--accent)] text-[var(--accent)] bg-[var(--accent)]/10"
                      : "border-[var(--border)] text-[var(--ink-faint)] hover:border-[var(--ink)]"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {pasteablePrompts.map((kit, idx) => (
              <button
                key={kit.id}
                type="button"
                onClick={() => setPromptModeIdx(idx)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-mono-num border cursor-pointer transition ${
                  promptModeIdx === idx
                    ? "bg-[var(--ink)] text-[var(--bg)] border-[var(--ink)]"
                    : "border-[var(--border)] text-[var(--ink-muted)] hover:border-[var(--ink)]"
                }`}
              >
                {kit.label} ({kit.duration})
              </button>
            ))}
          </div>

          <p className="text-[11px] text-[var(--ink-muted)]">{activePromptKit.description}</p>

          <pre className="text-[11px] font-mono-num whitespace-pre-wrap rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3 max-h-56 overflow-y-auto text-[var(--ink)] leading-relaxed">
            {renderedPrompt}
          </pre>
        </div>
      )}
    </section>
  );
}
