import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { SharedPhaseRibbonChart } from "./charts/SharedPhaseRibbonChart";
import type { RuntimeCapabilities } from "../lib/runtimeProbe";
import type { Snapshot } from "../lib/types";
import { CrossModelOutputsPanel } from "./CrossModelOutputsPanel";
import { ModelBaselineSheet } from "./ModelBaselineSheet";

interface Props {
  snapshot: Snapshot;
  runtime?: RuntimeCapabilities;
  onOpenLab: () => void;
}

export function CompareView({ snapshot, runtime, onOpenLab }: Props) {
  const skillNames = useMemo(
    () => ["chamuyo", ...snapshot.catalog.skills.map((s) => s.name)],
    [snapshot]
  );
  const [leftSkill, setLeftSkill] = useState(skillNames[1] ?? "deslopify");
  const [rightSkill, setRightSkill] = useState(skillNames[2] ?? "comic-pages");
  const [traceIdx, setTraceIdx] = useState(0);

  const v3Map = useMemo(() => {
    const p = snapshot.validation_lab.profiles.find((x) => x.id === "v3-gqm-calibrated");
    const m: Record<string, number> = {};
    p?.scores.forEach((s) => (m[s.skill] = s.score));
    return m;
  }, [snapshot]);

  const capacityData = useMemo(
    () =>
      snapshot.capacities.map((c) => ({
        name: c.id,
        label: c.label,
        "Without Skill": c.no_skill,
        "Past": c.past,
        "Present": c.present,
      })),
    [snapshot]
  );

  const getSkillSummary = (name: string) => {
    if (name === "chamuyo") {
      return {
        name: "chamuyo",
        version: snapshot.catalog.core.version,
        description: snapshot.catalog.core.description,
        tokens: snapshot.catalog.core.skill_tokens,
        phases: ["shadow-rehearse-x2", "runtime-tier-adapt", "gravity-scan", "chat-friction-gate", "explain-run"],
        score: 88,
      };
    }
    const found = snapshot.catalog.skills.find((s) => s.name === name);
    return {
      name,
      version: found?.version ?? snapshot.version,
      description: found?.description ?? "",
      tokens: found?.tokens.total ?? 0,
      phases: found?.phases ?? [],
      score: v3Map[name] ?? 85,
    };
  };

  const left = getSkillSummary(leftSkill);
  const right = getSkillSummary(rightSkill);
  const sharedPhases = left.phases.filter((p) => right.phases.includes(p));
  const activeTrace = snapshot.three_way_compares[traceIdx] ?? snapshot.three_way_compares[0];

  return (
    <div className="space-y-6 motion-fade">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-medium text-[var(--ink)]">Compare</h1>
          <p className="text-xs sm:text-sm text-[var(--ink-muted)]">
            Inspect live Claude, OpenAI, Ergo, and Bedrock Mantle prompt outputs alongside no-skill baselines and skill breakdowns.
          </p>
        </div>
        <button
          type="button"
          onClick={onOpenLab}
          className="min-h-[38px] px-3.5 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-xs font-medium cursor-pointer self-start sm:self-auto"
        >
          Open Detached Lab →
        </button>
      </header>

      {/* 6-Model Drive Baseline Comparison Sheet (21 Standardized Probes) + Pasteable New-Model Prompts */}
      <ModelBaselineSheet
        sheet={snapshot.baseline_radar?.comparison_sheet}
        pasteablePrompts={snapshot.baseline_radar?.pasteable_model_prompts}
      />

      {/* Live Cross-Model Prompt Outputs (Claude x OpenAI x Ergo x Bedrock Mantle) */}
      <CrossModelOutputsPanel snapshot={snapshot} runtime={runtime} />

      {/* Recharts: Without Skill vs Past vs Present */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
            Without Skill vs. Past vs. Present (C1–C6)
          </h2>
          <span className="text-[11px] font-mono-num text-[var(--ink-faint)]">Hover bars for exact deltas</span>
        </div>
        <div className="h-[260px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={capacityData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: "var(--ink-muted)" }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--ink-muted)" }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--surface)",
                  borderColor: "var(--border)",
                  borderRadius: "8px",
                  fontSize: "12px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
              <Bar dataKey="Without Skill" fill="#9ca3af" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Past" fill="#d97706" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Present" fill="#059669" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* Side-by-Side Skill Comparison */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
            Skill vs. Skill Breakdown
          </h2>
          <div className="flex items-center gap-2 text-xs">
            <select
              value={leftSkill}
              onChange={(e) => setLeftSkill(e.target.value)}
              className="min-h-[34px] px-2.5 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-[var(--ink)] font-mono-num"
            >
              {skillNames.map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
            <span className="text-[var(--ink-faint)]">vs</span>
            <select
              value={rightSkill}
              onChange={(e) => setRightSkill(e.target.value)}
              className="min-h-[34px] px-2.5 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-[var(--ink)] font-mono-num"
            >
              {skillNames.map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[left, right].map((s) => (
            <div key={s.name} className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-4 space-y-2">
              <div className="flex items-baseline justify-between">
                <h3 className="font-display text-xl font-medium text-[var(--ink)]">{s.name}</h3>
                <span className="font-mono-num text-xs text-[var(--pass)] font-semibold">Score {s.score.toFixed(0)}/100</span>
              </div>
              <div className="text-[11px] font-mono-num text-[var(--ink-faint)]">
                v{s.version} · {s.tokens} tokens · {s.phases.length} phases
              </div>
              <p className="text-xs text-[var(--ink-muted)] leading-relaxed">{s.description}</p>
            </div>
          ))}
        </div>

        <div className="text-xs text-[var(--ink-muted)]">
          <strong className="text-[var(--ink)]">Shared reusable phases ({sharedPhases.length}):</strong>{" "}
          {sharedPhases.length ? sharedPhases.join(", ") : "None"}
        </div>
      </section>

      {/* Zero-Overlap Shared Silent Phases Bipartite Ribbon */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
            How Subskills Tie Together (Shared Phases)
          </h2>
          <span className="text-[11px] font-mono-num text-[var(--ink-faint)]">
            {snapshot.catalog.phases.length} silent phases across {snapshot.catalog.skills.length} subskills
          </span>
        </div>
        <SharedPhaseRibbonChart
          skills={snapshot.catalog.skills}
          phases={snapshot.catalog.phases}
        />
      </section>

      {/* 3-Way Output Trace (Without Skill | Past | Present) */}
      {activeTrace && (
        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
                Output Trace: No-Skill vs. Past vs. Present
              </h2>
              <p className="text-xs text-[var(--ink-muted)] mt-0.5">{activeTrace.prompt}</p>
            </div>
            {snapshot.three_way_compares.length > 1 && (
              <div className="flex gap-1.5">
                {snapshot.three_way_compares.map((c, i) => (
                  <button
                    key={c.skill}
                    type="button"
                    onClick={() => setTraceIdx(i)}
                    className={`px-2.5 py-1 rounded text-xs font-mono-num border cursor-pointer ${
                      i === traceIdx ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]" : "border-[var(--border)] text-[var(--ink-muted)]"
                    }`}
                  >
                    {c.skill}
                  </button>
                ))}
              </div>
            )}
          </div>
          <div className="space-y-3">
            {activeTrace.lanes.map((lane) => (
              <div key={lane.phase} className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3.5 space-y-2">
                <div className="text-[11px] font-mono-num uppercase text-[var(--accent)]">{lane.phase}</div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                  <div className="space-y-1">
                    <div className="font-mono-num text-[10px] uppercase text-[var(--ink-faint)]">Without Skill</div>
                    <p className="text-[var(--ink-muted)]">{lane.no_skill}</p>
                  </div>
                  <div className="space-y-1">
                    <div className="font-mono-num text-[10px] uppercase text-[var(--ink-faint)]">Past Version</div>
                    <p className="text-[var(--ink-muted)]">{lane.past}</p>
                  </div>
                  <div className="space-y-1">
                    <div className="font-mono-num text-[10px] uppercase text-[var(--pass)]">Present</div>
                    <p className="text-[var(--ink)]">{lane.present}</p>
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
