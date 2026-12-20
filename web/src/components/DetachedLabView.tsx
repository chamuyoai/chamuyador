import { useRef, useState } from "react";
import { Check, Copy, Download, Play, Radio, ShieldCheck, Upload } from "lucide-react";
import { ALLOWED_ERGO_PROFILES, assertErgoModelId, buildCliCommand, buildGhActionSnippet, signDetachedSpec, verifyResultBundle } from "../lib/detached";
import type { RuntimeCapabilities } from "../lib/runtimeProbe";
import { saveDetachedResult, saveDetachedSpec } from "../lib/store";
import { persistDetachedExperiment, persistDetachedResult } from "../lib/amplifyDb";
import type { DetachedResultBundle, DetachedSpec, Snapshot } from "../lib/types";
import { CalibrationBarsSvg } from "./charts/CalibrationBarsSvg";

interface Props {
  snapshot: Snapshot;
  runtime: RuntimeCapabilities;
  initialSkill?: string;
  specs: DetachedSpec[];
  results: DetachedResultBundle[];
  onSpecsChange: (specs: DetachedSpec[]) => void;
  onResultsChange: (results: DetachedResultBundle[]) => void;
  onTestBridge: (url: string) => Promise<boolean>;
}

export function DetachedLabView({
  snapshot,
  runtime,
  initialSkill,
  specs,
  results,
  onSpecsChange,
  onResultsChange,
  onTestBridge,
}: Props) {
  const [skill, setSkill] = useState(initialSkill || "comic-pages");
  const [strategy, setStrategy] = useState<"tpe" | "thompson">("tpe");
  const [objective, setObjective] = useState<"weighted" | "pareto" | "efficiency">("pareto");
  const [targetRuntime, setTargetRuntime] = useState("bedrock-ergo-us-east-1");
  const [modelId, setModelId] = useState<"us.amazon.ergo-1.0" | "global.amazon.ergo-1.0">("us.amazon.ergo-1.0");
  const [liveBedrock, setLiveBedrock] = useState(true);
  const [rollouts, setRollouts] = useState(36);
  const [iterations, setIterations] = useState(4);
  const [includeDecay, setIncludeDecay] = useState(true);
  const [includeDrift, setIncludeDrift] = useState(true);
  const [includeRatchet, setIncludeRatchet] = useState(true);
  const [notes, setNotes] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [bridgeInput, setBridgeInput] = useState(runtime.bridge_url || "http://127.0.0.1:8787");
  const [bridgeBusy, setBridgeBusy] = useState(false);
  const [runBusy, setRunBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const stageSpec = async () => {
    const verifiedModel = assertErgoModelId(modelId);
    const id = `det-${skill}-${Date.now().toString(36)}`;
    const spec = await signDetachedSpec({
      schema: "chamuyador.detached_experiment.v1",
      experiment_id: id,
      created_at: new Date().toISOString(),
      origin_host: runtime.profile,
      target_runtime: targetRuntime,
      model_policy: {
        ...snapshot.model_policy,
        model_id: verifiedModel,
      },
      skill,
      optimizer: {
        engine: "strands_evals.optimization.Optimizer",
        search_strategy: strategy,
        objective_mode: objective,
        bayes_bench: true,
        live_bedrock_ergo: liveBedrock,
        max_rollouts: rollouts,
        max_iterations: iterations,
        seed: 42,
        split: { train: 0.5, validation: 0.25, test: 0.25 },
      },
      waves: {
        wave_0_decay: includeDecay,
        wave_0_drift: includeDrift,
        wave_3_ratchet: includeRatchet,
      },
      notes: notes.trim(),
    });
    await saveDetachedSpec(spec);
    void persistDetachedExperiment(spec);
    onSpecsChange([spec, ...specs]);
    setStatusMsg(`Staged detached spec ${spec.experiment_id} (SHA-256 ${spec.spec_sha256.slice(0, 12)}…).`);
  };

  const downloadSpec = (spec: DetachedSpec) => {
    const blob = new Blob([JSON.stringify(spec, null, 2) + "\n"], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${spec.experiment_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const copy = async (key: string, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1500);
  };

  const handleImport = async (file: File) => {
    try {
      const parsed = JSON.parse(await file.text()) as DetachedResultBundle;
      const matched = specs.find((s) => s.experiment_id === parsed.experiment_id);
      const check = await verifyResultBundle(parsed, matched?.spec_sha256);
      if (!check.valid) {
        setStatusMsg(`Rejected bundle: ${check.reason}`);
        return;
      }
      await saveDetachedResult(parsed);
      void persistDetachedResult(parsed);
      onResultsChange([parsed, ...results.filter((r) => r.experiment_id !== parsed.experiment_id)]);
      setStatusMsg(`Verified & imported ${parsed.experiment_id} (${parsed.provenance}).`);
    } catch (err) {
      setStatusMsg(`Could not parse JSON bundle: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const dispatchLiveBridge = async (spec: DetachedSpec) => {
    if (!runtime.bridge_url) return;
    setRunBusy(true);
    try {
      const res = await fetch(`${runtime.bridge_url.replace(/\/+$/, "")}/api/detached/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(spec),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const bundle = (await res.json()) as DetachedResultBundle;
      const check = await verifyResultBundle(bundle, spec.spec_sha256);
      if (!check.valid) throw new Error(check.reason);
      await saveDetachedResult(bundle);
      void persistDetachedResult(bundle);
      onResultsChange([bundle, ...results.filter((r) => r.experiment_id !== bundle.experiment_id)]);
      setStatusMsg(`Live Strands bridge finished ${spec.experiment_id} (${bundle.provenance}).`);
    } catch (err) {
      setStatusMsg(`Bridge run failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setRunBusy(false);
    }
  };

  const skillOptions = ["chamuyador-self", "chamuyo", ...snapshot.catalog.skills.map((s) => s.name)];

  return (
    <div className="space-y-8 motion-fade">
      <header className="space-y-1">
        <div className="text-[11px] font-mono-num uppercase tracking-[0.14em] text-[var(--accent)]">
          Detached AWS Strands Architecture
        </div>
        <h1 className="font-display text-4xl font-medium">Detached Lab</h1>
        <p className="text-sm text-[var(--ink-muted)] max-w-2xl">
          Because this studio can run on AWS Amplify CDN outside a Hydrogen/AI Studio or local Python runtime, every experiment compiles to a signed, portable JSON packet executed detached and re-verified here.
        </p>
      </header>

      {/* 5-Tier Prompt Testing Hierarchy (T0 -> T4) & Standalone Idea Library */}
      {snapshot.prompt_hierarchy && (
        <section className="border border-[var(--border)] rounded-2xl bg-[var(--surface)] p-5 sm:p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--accent)]">
                Cheap-First Escalation Ladder · Standalone Best Practices
              </div>
              <h2 className="font-display text-2xl font-medium">Prompt Testing Hierarchy (T0 → T4) & Idea Library</h2>
            </div>
            <div className="flex items-center gap-2 font-mono-num text-[11px]">
              <span className="px-2.5 py-1 rounded-full bg-[var(--accent-soft)] text-[var(--accent)] font-medium">
                {snapshot.prompt_hierarchy.ideas_total} ideas tracked
              </span>
              <span className="px-2.5 py-1 rounded-full bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0] font-medium">
                {snapshot.prompt_hierarchy.graduated_to_t2_count} T1→T2 graduates
              </span>
            </div>
          </div>

          {/* Visual 5-Tier Funnel (Wide T0/T1 cheap base -> selective T3/T4 top) */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-2.5">
            {snapshot.prompt_hierarchy.tiers.map((tier, idx) => {
              const accents = ["#059669", "#0ea5e9", "#6366f1", "#d97706", "#c2410c"];
              const color = accents[idx] ?? "#475569";
              return (
                <div
                  key={tier.tier}
                  className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5 space-y-2 flex flex-col justify-between"
                  style={{ borderTopWidth: "3px", borderTopColor: color }}
                >
                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-mono-num text-xs font-bold" style={{ color }}>
                        {tier.tier}
                      </span>
                      <span className="font-mono-num text-[10px] text-[var(--ink-faint)]">{tier.cost_band}</span>
                    </div>
                    <div className="text-xs font-semibold text-[var(--ink)] leading-snug">{tier.name}</div>
                    <div className="text-[11px] text-[var(--ink-muted)] leading-relaxed">{tier.repeat_cadence}</div>
                  </div>
                  <div className="pt-2 border-t border-[var(--border)]/60 text-[10.5px] font-mono-num text-[var(--ink-faint)]">
                    Gate: <span className="text-[var(--ink)]">{tier.graduation_gate}</span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Live Idea & Iteration Library Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {snapshot.prompt_hierarchy.library_snapshot.map((idea) => (
              <div
                key={idea.id}
                className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5 space-y-2 flex flex-col justify-between"
              >
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono-num text-[11px] font-semibold text-[var(--accent)]">
                      {idea.target_skill}
                    </span>
                    <div className="flex items-center gap-1.5 font-mono-num text-[10.5px]">
                      <span className="px-2 py-0.5 rounded-full bg-[#ecfdf5] text-[#047857] border border-[#a7f3d0]">
                        {idea.tier_status}
                      </span>
                      <span className="text-[var(--ink-muted)]">pass^3 {Math.round(idea.pass_pow_3 * 100)}%</span>
                    </div>
                  </div>
                  <div className="text-xs font-medium text-[var(--ink)] leading-snug">{idea.hypothesis}</div>
                  <div className="text-[11px] text-[var(--ink-muted)]">
                    <span className="font-semibold text-[var(--ink)]">Guard:</span> {idea.counter_balance}
                  </div>
                </div>
                <div className="pt-2 border-t border-[var(--border)]/60 flex items-center justify-between gap-2 text-[10.5px] text-[var(--ink-faint)]">
                  <span className="truncate" title={idea.last_learning}>
                    {idea.last_learning}
                  </span>
                  <span className="font-mono-num shrink-0">{idea.runs} runs</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Host Capability Probe */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Radio className="w-4 h-4 text-[var(--accent)]" />
            <h2 className="font-display text-2xl font-medium">Host Capability Probe</h2>
          </div>
          <span
            className="font-mono-num text-xs font-medium px-3 py-1 rounded-md border"
            style={{
              borderColor: runtime.experiments_mode === "live-bridge" ? "var(--pass)" : "var(--warn)",
              color: runtime.experiments_mode === "live-bridge" ? "var(--pass)" : "var(--warn)",
              background: runtime.experiments_mode === "live-bridge" ? "var(--pass-soft)" : "var(--warn-soft)",
            }}
          >
            {runtime.label}
          </span>
        </div>
        <p className="text-sm text-[var(--ink-muted)] leading-relaxed">{runtime.reason}</p>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-2.5 text-xs font-mono-num">
          {[
            ["Hydrogen Host", runtime.is_hydrogen_system ? "YES" : "NO"],
            ["Python Strands", runtime.has_python_strands ? "ONLINE" : "DETACHED"],
            ["Subprocess", runtime.has_local_subprocess ? "YES" : "NO"],
            ["Experiment Mode", runtime.experiments_mode.toUpperCase()],
            ["Drive Bus Ready", runtime.has_drive_bus ? "YES" : "NO"],
          ].map(([k, v]) => (
            <div key={k} className="border paper-rule rounded-lg p-3 bg-[var(--bg)]">
              <div className="text-[10.5px] text-[var(--ink-faint)] uppercase">{k}</div>
              <div className="mt-0.5 font-semibold text-[var(--ink)]">{v}</div>
            </div>
          ))}
        </div>

        {/* Optional Local Bridge Connector */}
        <details className="pt-2 border-t paper-rule">
          <summary className="text-xs font-medium text-[var(--accent)] cursor-pointer">
            Optional: Connect a live local Python Strands bridge
          </summary>
          <div className="mt-3 flex flex-col sm:flex-row gap-2">
            <input
              type="url"
              value={bridgeInput}
              onChange={(e) => setBridgeInput(e.target.value)}
              placeholder="http://127.0.0.1:8787"
              className="flex-1 min-h-[38px] px-3 rounded-md border border-[var(--border)] bg-[var(--bg)] text-xs font-mono-num"
            />
            <button
              type="button"
              disabled={bridgeBusy}
              onClick={async () => {
                setBridgeBusy(true);
                const ok = await onTestBridge(bridgeInput);
                setStatusMsg(ok ? `Connected live Strands bridge at ${bridgeInput}.` : `No bridge responded at ${bridgeInput}. Staying in detached mode.`);
                setBridgeBusy(false);
              }}
              className="min-h-[38px] px-4 rounded-md bg-[var(--ink)] text-[var(--surface)] text-xs font-medium cursor-pointer disabled:opacity-60"
            >
              {bridgeBusy ? "Probing…" : "Probe /health"}
            </button>
          </div>
          <p className="mt-2 text-[11px] font-mono-num text-[var(--ink-faint)]">
            Start locally with: <code>cd chamuyador/runner &amp;&amp; .venv/bin/python -m chamuyador.cli serve-bridge --port 8787</code>
          </p>
        </details>
      </section>

      {statusMsg && (
        <div role="status" aria-live="polite" className="border border-[var(--accent)]/40 bg-[var(--accent-soft)]/50 rounded-lg px-4 py-3 text-xs text-[var(--ink)]">
          {statusMsg}
        </div>
      )}

      {/* Composer + Result Importer */}
      <section className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        <div className="lg:col-span-3 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-display text-2xl font-medium">Compose Detached Strands Experiment</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <label className="space-y-1">
              <span className="text-[var(--ink-faint)] font-mono-num uppercase">Target Skill</span>
              <select value={skill} onChange={(e) => setSkill(e.target.value)} className="w-full min-h-[38px] px-2.5 rounded border border-[var(--border)] bg-[var(--bg)] font-mono-num">
                {skillOptions.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-[var(--ink-faint)] font-mono-num uppercase">Worker Runtime</span>
              <select value={targetRuntime} onChange={(e) => setTargetRuntime(e.target.value)} className="w-full min-h-[38px] px-2.5 rounded border border-[var(--border)] bg-[var(--bg)] font-mono-num">
                <option value="bedrock-ergo-us-east-1">Amazon Bedrock + Ergo 1.0 (us-east-1)</option>
                <option value="github-actions-bedrock-ergo">GitHub Actions → Bedrock Ergo 1.0</option>
                <option value="local-worker-bedrock-ergo">Local Python Worker → Bedrock Ergo 1.0</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-[var(--ink-faint)] font-mono-num uppercase">Ergo Inference Profile</span>
              <select value={modelId} onChange={(e) => setModelId(e.target.value as "us.amazon.ergo-1.0" | "global.amazon.ergo-1.0")} className="w-full min-h-[38px] px-2.5 rounded border border-[var(--border)] bg-[var(--bg)] font-mono-num">
                {ALLOWED_ERGO_PROFILES.map((p) => (
                  <option key={p} value={p}>{p}</option>
                ))}
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-[var(--ink-faint)] font-mono-num uppercase">Search Strategy</span>
              <select value={strategy} onChange={(e) => setStrategy(e.target.value as "tpe" | "thompson")} className="w-full min-h-[38px] px-2.5 rounded border border-[var(--border)] bg-[var(--bg)] font-mono-num">
                <option value="tpe">TPE + BayesBenchModel</option>
                <option value="thompson">Thompson (choices) + TPE (nums)</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-[var(--ink-faint)] font-mono-num uppercase">Objective</span>
              <select value={objective} onChange={(e) => setObjective(e.target.value as "weighted" | "pareto" | "efficiency")} className="w-full min-h-[38px] px-2.5 rounded border border-[var(--border)] bg-[var(--bg)] font-mono-num">
                <option value="pareto">Pareto (Craft × Efficiency)</option>
                <option value="weighted">WeightedSum (Craft+C1–C6+Eff)</option>
                <option value="efficiency">Efficiency-Heavy</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-[var(--ink-faint)] font-mono-num uppercase">Max Rollouts ({rollouts})</span>
              <input type="range" min={24} max={120} step={4} value={rollouts} onChange={(e) => setRollouts(Number(e.target.value))} className="w-full" />
            </label>
            <label className="space-y-1">
              <span className="text-[var(--ink-faint)] font-mono-num uppercase">Iterations ({iterations})</span>
              <input type="range" min={2} max={10} step={1} value={iterations} onChange={(e) => setIterations(Number(e.target.value))} className="w-full" />
            </label>
          </div>
          <div className="flex flex-wrap gap-4 text-xs">
            <label className="inline-flex items-center gap-1.5 cursor-pointer font-medium text-[var(--accent)]"><input type="checkbox" checked={liveBedrock} onChange={(e) => setLiveBedrock(e.target.checked)} /> Live Bedrock Ergo Reflection</label>
            <label className="inline-flex items-center gap-1.5 cursor-pointer"><input type="checkbox" checked={includeDecay} onChange={(e) => setIncludeDecay(e.target.checked)} /> Wave 0 Memory Decay</label>
            <label className="inline-flex items-center gap-1.5 cursor-pointer"><input type="checkbox" checked={includeDrift} onChange={(e) => setIncludeDrift(e.target.checked)} /> Wave 0 Drift Watch</label>
            <label className="inline-flex items-center gap-1.5 cursor-pointer"><input type="checkbox" checked={includeRatchet} onChange={(e) => setIncludeRatchet(e.target.checked)} /> Wave 3 Monotonic Ratchet</label>
          </div>
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Optional hypothesis or experiment note…"
            className="w-full min-h-[38px] px-3 rounded border border-[var(--border)] bg-[var(--bg)] text-xs"
          />
          <button
            type="button"
            onClick={stageSpec}
            className="min-h-[42px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-sm font-medium cursor-pointer inline-flex items-center gap-2"
          >
            <ShieldCheck className="w-4 h-4" /> Sign & Stage Detached Spec
          </button>
        </div>

        {/* Result Bundle Importer */}
        <div className="lg:col-span-2 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 flex flex-col justify-between gap-4">
          <div className="space-y-2">
            <h2 className="font-display text-2xl font-medium">Verify & Ingest Bundle</h2>
            <p className="text-xs text-[var(--ink-muted)]">
              Drop a <code className="font-mono-num">.result.json</code> emitted by the Python Strands runner or GitHub Actions. We verify its canonical SHA-256 digest before accepting it.
            </p>
          </div>
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            className="border-2 border-dashed border-[var(--border)] hover:border-[var(--accent)] rounded-xl p-8 text-center space-y-2 cursor-pointer transition"
          >
            <Upload className="w-6 h-6 mx-auto text-[var(--accent)]" />
            <div className="text-sm font-medium">Choose .result.json bundle</div>
            <div className="text-[11px] font-mono-num text-[var(--ink-faint)]">chamuyador.detached_result.v1</div>
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="application/json,.json"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void handleImport(f);
              e.target.value = "";
            }}
          />
          <div className="text-[11px] font-mono-num text-[var(--ink-faint)]">
            {results.length} verified bundle(s) stored in browser IndexedDB.
          </div>
        </div>
      </section>

      {/* Detached Queue */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
        <h2 className="font-display text-2xl font-medium">Detached Experiment Queue ({specs.length})</h2>
        <div className="space-y-3">
          {specs.map((s) => {
            const matchedRes = results.find((r) => r.experiment_id === s.experiment_id);
            const cli = buildCliCommand(s);
            const gh = buildGhActionSnippet(s);
            return (
              <div key={s.experiment_id} className="border paper-rule rounded-lg p-4 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="font-mono-num text-sm font-semibold text-[var(--ink)]">{s.experiment_id}</div>
                    <div className="text-xs font-mono-num text-[var(--ink-muted)]">
                      {s.skill} · {s.model_policy?.model_id ?? "us.amazon.ergo-1.0"} · {s.optimizer.search_strategy} · {s.optimizer.objective_mode} · {s.optimizer.max_rollouts} rollouts · sha {s.spec_sha256.slice(0, 12)}
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    {matchedRes ? (
                      <span className="font-mono-num text-[var(--pass)] font-semibold">VERIFIED · {matchedRes.provenance}</span>
                    ) : (
                      <span className="font-mono-num text-[var(--warn)]">PENDING WORKER</span>
                    )}
                    <button type="button" onClick={() => downloadSpec(s)} className="px-2.5 py-1.5 rounded border border-[var(--border)] cursor-pointer inline-flex items-center gap-1">
                      <Download className="w-3.5 h-3.5" /> Spec
                    </button>
                    <button type="button" onClick={() => copy(`cli-${s.experiment_id}`, cli)} className="px-2.5 py-1.5 rounded border border-[var(--border)] cursor-pointer inline-flex items-center gap-1">
                      {copiedKey === `cli-${s.experiment_id}` ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />} CLI
                    </button>
                    {runtime.experiments_mode === "live-bridge" && (
                      <button
                        type="button"
                        disabled={runBusy}
                        onClick={() => void dispatchLiveBridge(s)}
                        className="px-2.5 py-1.5 rounded bg-[var(--accent)] text-white cursor-pointer inline-flex items-center gap-1"
                      >
                        <Play className="w-3 h-3" /> Run Live
                      </button>
                    )}
                  </div>
                </div>
                <details className="text-[11px] font-mono-num">
                  <summary className="text-[var(--ink-faint)] cursor-pointer">Dispatch commands (Python CLI &amp; GitHub Actions)</summary>
                  <div className="mt-2 space-y-1.5 bg-[var(--bg)] p-3 rounded border paper-rule overflow-x-auto">
                    <div>{cli}</div>
                    <div className="text-[var(--ink-muted)]">{gh}</div>
                  </div>
                </details>
              </div>
            );
          })}
        </div>
      </section>

      {/* Validation Calibration Lab (v1-v4) */}
      <section className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        <div className="lg:col-span-3 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-display text-2xl font-medium">Validation Calibration Lab (v1–v4)</h2>
          <p className="text-xs text-[var(--ink-muted)]">
            Evaluates the evaluator itself: tracks ceiling saturation (rubber-stamp inflation) against discrimination index.
          </p>
          <CalibrationBarsSvg profiles={snapshot.validation_lab.profiles} />
        </div>
        <div className="lg:col-span-2 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-3">
          <h2 className="font-display text-2xl font-medium">Evaluator Blind Spots</h2>
          <ul className="space-y-3 text-xs">
            {snapshot.validation_lab.blind_spots.map((b) => (
              <li key={b.id} className="border-b paper-rule pb-3 last:border-b-0 last:pb-0">
                <div className="flex items-center justify-between gap-2">
                  <strong className="text-[var(--ink)]">{b.title}</strong>
                  <span className="font-mono-num text-[var(--accent)]">{b.status}</span>
                </div>
                <p className="text-[var(--ink-muted)] mt-1">{b.detail}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
