import { useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  ReactFlow,
  ReactFlowProvider,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/style.css";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { ArrowRight, CalendarPlus, CheckCircle2, X, XCircle } from "lucide-react";
import { AtomicTimelineAndForge } from "./AtomicTimelineAndForge";
import { layoutDagreGraph } from "../lib/dagreLayout";
import { addLabEvent, loadLabEvents, type LabEvent } from "../lib/labEvents";
import type { Snapshot, StrandsRun } from "../lib/types";

interface CausalNodeDetail {
  id: string;
  kind: "event" | "evolution";
  title: string;
  subtitle: string;
  date: string;
  failed?: string;
  succeeded?: string;
  fedInto?: string;
  detail?: string;
}

const EVOLUTION_NODES: Array<{
  id: string;
  skill: string;
  date: string;
  trigger: string;
  failed: string;
  succeeded: string;
  fedInto: string;
  causedBy: string;
}> = [
  {
    id: "evo-chamuyo",
    skill: "chamuyo",
    date: "2026-12-19",
    trigger: "96.6% Delta Cut + Zero Interruptions",
    failed: "29,785w bloat + 'Which one first?' menus + leaked P0–P5 traces.",
    succeeded: "60–85w Delta Cards (`Fix up front` / `Research` / `Taste`) + `chat-friction-gate`.",
    fedInto: "Fast-Thinker posture across every subskill & Google Agent card.",
    causedBy: "evt-v9-delta-cut",
  },
  {
    id: "evo-deslopify",
    skill: "deslopify",
    date: "2026-12-19",
    trigger: "Faithful Cleanup (No Reimagining)",
    failed: "Aggressive rebuilds swapped layouts & flattened dark flyers into pale templates.",
    succeeded: "Locked `faithful-craft` tenets: preserve original composition/facts, strip only AI slop.",
    fedInto: "Identified next gap: watermark removal / pixel inpaint step.",
    causedBy: "evt-v9-delta-cut",
  },
  {
    id: "evo-comic",
    skill: "comic-pages",
    date: "2026-12-19",
    trigger: "Human Cartoonist Imagination + Parallel Waves",
    failed: "Safe 6-panel grids, baked page numbers, leaked `35mm` borders, CSS stubs.",
    succeeded: "Keyframe-locked 6-page waves ('Velvet & Bone' 30/30 real pages) + `post-wave-visual-qa`.",
    fedInto: "Pushed human-craft framing into `creative-drive-rotation`.",
    causedBy: "evt-velvet-bone",
  },
  {
    id: "evo-bass",
    skill: "bass-practice",
    date: "2026-12-19",
    trigger: "Human Bass Coach + Lyria Tracks",
    failed: "Offline Pareto shrank bars 4 → 2; LLM tabs hallucinated 1-fret errors (F#1 vs G1).",
    succeeded: "Deterministic `E-A-D-G` fret math validator + Track A/B Lyria prompts.",
    fedInto: "Identified next gap: live Lyria audio stem playback.",
    causedBy: "evt-oss-pivot",
  },
  {
    id: "evo-es-en",
    skill: "regional-es-en",
    date: "2026-12-19",
    trigger: "Non-1-to-1 Regional Divergence + Quick-Start",
    failed: "Single Spain/Mexico gloss; offline TPE shrank `min_regions` 4 → 2.",
    succeeded: "Added `aim: accuracy-and-divergence`, 5-region produce map, and `clarity-and-flexibility-first`.",
    fedInto: "Tenet-driven evaluation so practical skills optimize clarity & accuracy over fluff.",
    causedBy: "evt-neon-access",
  },
  {
    id: "evo-story-sparks",
    skill: "story-sparks",
    date: "2026-12-19",
    trigger: "5-Way THIS + THAT Ideation Collider",
    failed: "Default AI prompts collapsed onto secret libraries, memory cafes, and inline playbook cloning.",
    succeeded: "Orthogonal 5-spark spread (Style × Genre × Setting × Resolution) + zero-cliché graveyard + Pick/Splice/Respin handoff.",
    fedInto: "Feeds directly into `comic-pages` and creative ideation cycles with 0 repeat overlap across spins.",
    causedBy: "evt-neon-access",
  },
];

function CausalEvolutionGraph({
  events,
  selectedId,
  onSelect,
}: {
  events: LabEvent[];
  selectedId: string;
  onSelect: (detail: CausalNodeDetail) => void;
}) {
  const detailMap = useMemo(() => {
    const m = new Map<string, CausalNodeDetail>();
    for (const ev of events) {
      m.set(ev.id, {
        id: ev.id,
        kind: "event",
        title: ev.title,
        subtitle: ev.kind,
        date: ev.date,
        detail: ev.detail,
      });
    }
    for (const e of EVOLUTION_NODES) {
      m.set(e.id, {
        id: e.id,
        kind: "evolution",
        title: `${e.skill}: ${e.trigger}`,
        subtitle: e.skill,
        date: e.date,
        failed: e.failed,
        succeeded: e.succeeded,
        fedInto: e.fedInto,
      });
    }
    return m;
  }, [events]);

  const { nodes, edges } = useMemo(() => {
    const rawNodes: Node[] = [];
    const rawEdges: Edge[] = [];

    events.slice(0, 5).forEach((ev) => {
      const isSel = ev.id === selectedId;
      rawNodes.push({
        id: ev.id,
        position: { x: 0, y: 0 },
        style: {
          width: 225,
          height: 66,
          padding: "8px 12px",
          borderRadius: 12,
          border: isSel ? "2px solid #6366f1" : "1px solid #6366f180",
          background: "var(--surface)",
          color: "var(--ink)",
          cursor: "pointer",
        },
        data: {
          label: (
            <div className="text-left leading-tight">
              <div className="text-[9px] font-mono uppercase text-[#6366f1] font-bold">
                {ev.kind} · {ev.date}
              </div>
              <div className="text-[11px] font-semibold mt-0.5 line-clamp-2">{ev.title}</div>
            </div>
          ),
        },
      });
    });

    EVOLUTION_NODES.forEach((e) => {
      const isSel = e.id === selectedId;
      rawNodes.push({
        id: e.id,
        position: { x: 0, y: 0 },
        style: {
          width: 235,
          height: 68,
          padding: "8px 12px",
          borderRadius: 12,
          border: isSel ? "2px solid #059669" : "1px solid var(--border)",
          background: "var(--surface)",
          color: "var(--ink)",
          cursor: "pointer",
        },
        data: {
          label: (
            <div className="text-left leading-tight">
              <div className="text-[9px] font-mono uppercase text-[#059669] font-bold">
                {e.skill} · evolved
              </div>
              <div className="text-[11px] font-semibold mt-0.5 line-clamp-2">{e.trigger}</div>
            </div>
          ),
        },
      });

      if (events.some((ev) => ev.id === e.causedBy)) {
        rawEdges.push({
          id: `${e.causedBy}->${e.id}`,
          source: e.causedBy,
          target: e.id,
          animated: true,
          style: { stroke: "#059669", strokeWidth: 1.8, opacity: 0.75 },
          markerEnd: { type: MarkerType.ArrowClosed, color: "#059669", width: 14, height: 14 },
        });
      }
    });

    return layoutDagreGraph(rawNodes, rawEdges, { direction: "LR", ranksep: 110, nodesep: 24 });
  }, [events, selectedId]);

  return (
    <div className="h-[400px] w-full rounded-2xl border border-[var(--border)] studio-canvas-bg overflow-hidden shadow-sm">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodeClick={(_e, node) => {
          const found = detailMap.get(node.id);
          if (found) onSelect(found);
        }}
        fitView
        fitViewOptions={{ padding: 0.16 }}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={22} size={1.2} color="#d6cbb9" />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}

export function EvolutionView({ snapshot }: { snapshot: Snapshot }) {
  const [events, setEvents] = useState<LabEvent[]>(() => loadLabEvents());
  const [selectedNode, setSelectedNode] = useState<CausalNodeDetail>({
    id: EVOLUTION_NODES[0].id,
    kind: "evolution",
    title: `${EVOLUTION_NODES[0].skill}: ${EVOLUTION_NODES[0].trigger}`,
    subtitle: EVOLUTION_NODES[0].skill,
    date: EVOLUTION_NODES[0].date,
    failed: EVOLUTION_NODES[0].failed,
    succeeded: EVOLUTION_NODES[0].succeeded,
    fedInto: EVOLUTION_NODES[0].fedInto,
  });
  const [showAddEvent, setShowAddEvent] = useState(false);
  const [evtDate, setEvtDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [evtKind, setEvtKind] = useState<LabEvent["kind"]>("model-shift");
  const [evtTitle, setEvtTitle] = useState("");
  const [evtDetail, setEvtDetail] = useState("");
  const [selectedRun, setSelectedRun] = useState<StrandsRun | null>(snapshot.strands_runs[0] ?? null);

  const ratchetData = useMemo(
    () =>
      snapshot.ratchet.generations.map((g) => ({
        name: `Gen ${g.gen}`,
        Score: g.score,
        "Worst Genre": g.worst_genre,
      })),
    [snapshot]
  );

  // Pareto Efficiency vs Craft Score Scatter Space across all active skills
  const paretoData = useMemo(() => {
    const v3 = snapshot.validation_lab.profiles.find((p) => p.id === "v3-gqm-calibrated");
    const v3Map = new Map((v3?.scores ?? []).map((s) => [s.skill, s.score]));
    return snapshot.catalog.skills.map((s) => ({
      name: s.name,
      tokens: s.tokens.total,
      score: Math.round(v3Map.get(s.name) ?? 86),
      phases: s.phases.length,
    }));
  }, [snapshot]);

  const handleAddEvent = () => {
    if (!evtTitle.trim()) return;
    setEvents((prev) => addLabEvent(prev, { date: evtDate, kind: evtKind, title: evtTitle, detail: evtDetail }));
    setEvtTitle("");
    setEvtDetail("");
    setShowAddEvent(false);
  };

  return (
    <div className="space-y-6 motion-fade">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--ink-faint)]">
            Chronological Timeline · Atomic Prompt/Failure Ledger · Aggressive Possibility Forge
          </div>
          <h1 className="font-display text-3xl font-medium text-[var(--ink)]">Evolution</h1>
        </div>
        <button
          type="button"
          onClick={() => setShowAddEvent((v) => !v)}
          className="min-h-[34px] px-3 rounded-lg border border-[var(--border)] hover:border-[var(--ink)] text-xs font-medium text-[var(--ink)] inline-flex items-center gap-1.5 cursor-pointer self-start sm:self-auto"
        >
          <CalendarPlus className="w-3.5 h-3.5" /> Log Model / Event Shift
        </button>
      </header>

      {showAddEvent && (
        <div className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-4 space-y-2.5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input
              type="date"
              value={evtDate}
              onChange={(e) => setEvtDate(e.target.value)}
              className="min-h-[34px] px-2.5 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs font-mono-num"
            />
            <select
              value={evtKind}
              onChange={(e) => setEvtKind(e.target.value as LabEvent["kind"])}
              className="min-h-[34px] px-2.5 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs font-mono-num"
            >
              <option value="model-shift">Model Shift</option>
              <option value="infra">Infrastructure</option>
              <option value="catalog">Catalog Change</option>
              <option value="milestone">Milestone</option>
            </select>
            <input
              type="text"
              value={evtTitle}
              onChange={(e) => setEvtTitle(e.target.value)}
              placeholder="e.g. Unlocked Claude Haiku on Bedrock"
              className="min-h-[34px] px-3 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs"
            />
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              value={evtDetail}
              onChange={(e) => setEvtDetail(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleAddEvent()}
              placeholder="Impact on skills…"
              className="flex-1 min-h-[34px] px-3 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs"
            />
            <button
              type="button"
              onClick={handleAddEvent}
              className="min-h-[34px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-xs font-medium cursor-pointer"
            >
              Add Node
            </button>
          </div>
        </div>
      )}

      {/* Chronological Timeline + Atomic Prompt/Failure Ledger + Aggressive Possibility Forge */}
      <AtomicTimelineAndForge
        timeline={snapshot.baseline_radar?.evolution_timeline}
        atomicLedger={snapshot.baseline_radar?.atomic_ledger}
        forgeBets={snapshot.baseline_radar?.aggressive_possibility_forge}
      />

      {/* Primary Interactive Causal Evolution DAG (Events -> Subskill Evolutions) */}
      <ReactFlowProvider>
        <CausalEvolutionGraph events={events} selectedId={selectedNode.id} onSelect={setSelectedNode} />
      </ReactFlowProvider>

      {/* Compact Node Inspector Drawer */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-4 sm:p-5 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="font-mono-num text-[10px] uppercase px-2 py-0.5 rounded bg-[var(--bg)] border border-[var(--border)] text-[var(--accent)]">
              {selectedNode.subtitle}
            </span>
            <h2 className="font-display text-lg font-medium text-[var(--ink)]">{selectedNode.title}</h2>
          </div>
          <span className="font-mono-num text-[11px] text-[var(--ink-faint)]">{selectedNode.date}</span>
        </div>

        {selectedNode.kind === "event" ? (
          <p className="text-xs text-[var(--ink-muted)]">{selectedNode.detail}</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="rounded-lg bg-[var(--bg)] border border-[var(--border)] p-3 space-y-1">
              <div className="inline-flex items-center gap-1 font-mono-num text-[10px] uppercase text-[var(--fail)] font-semibold">
                <XCircle className="w-3 h-3" /> Failed
              </div>
              <p className="text-[var(--ink-muted)]">{selectedNode.failed}</p>
            </div>
            <div className="rounded-lg bg-[var(--bg)] border border-[var(--border)] p-3 space-y-1">
              <div className="inline-flex items-center gap-1 font-mono-num text-[10px] uppercase text-[var(--pass)] font-semibold">
                <CheckCircle2 className="w-3 h-3" /> Succeeded
              </div>
              <p className="text-[var(--ink)]">{selectedNode.succeeded}</p>
            </div>
            <div className="rounded-lg bg-[var(--bg)] border border-[var(--border)] p-3 space-y-1">
              <div className="inline-flex items-center gap-1 font-mono-num text-[10px] uppercase text-[#6366f1] font-semibold">
                <ArrowRight className="w-3 h-3" /> Fed Next
              </div>
              <p className="text-[var(--ink-muted)]">{selectedNode.fedInto}</p>
            </div>
          </div>
        )}
      </section>

      {/* Visual Metric Space: Pareto Scatter (Tokens vs Score) + Ratchet Curve */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink)]">
              Pareto Space (Token Weight vs. Craft Score)
            </h2>
            <span className="text-[10px] font-mono-num text-[var(--ink-faint)]">Top-left = leanest + strongest</span>
          </div>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 16, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis type="number" dataKey="tokens" name="Tokens" unit="t" tick={{ fontSize: 11, fill: "var(--ink-muted)" }} />
                <YAxis type="number" dataKey="score" name="Score" domain={[70, 100]} tick={{ fontSize: 11, fill: "var(--ink-muted)" }} />
                <ZAxis type="number" dataKey="phases" range={[80, 260]} name="Phases" />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  contentStyle={{
                    backgroundColor: "var(--surface)",
                    borderColor: "var(--border)",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Scatter name="Subskills" data={paretoData} fill="#6366f1" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink)]">
              Monotonic Ratchet (+{snapshot.ratchet.lift} pts)
            </h2>
            <span className="text-[10px] font-mono-num text-[var(--pass)]">
              {snapshot.ratchet.gen0_score} → {snapshot.ratchet.champion_score}
            </span>
          </div>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={ratchetData} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}>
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
                <Legend wrapperStyle={{ fontSize: "11px" }} />
                <Area type="monotone" dataKey="Score" stroke="#059669" fill="#059669" fillOpacity={0.14} strokeWidth={2} />
                <Area type="monotone" dataKey="Worst Genre" stroke="#d97706" fill="#d97706" fillOpacity={0.07} strokeWidth={1.5} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Compact Run Selector Pills + Inspector */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink)]">
            Run Inspector ({snapshot.strands_runs.length})
          </span>
          <div className="flex flex-wrap gap-1.5">
            {snapshot.strands_runs.map((run) => {
              const active = selectedRun?.skill === run.skill && selectedRun?.best_candidate_id === run.best_candidate_id;
              return (
                <button
                  key={`${run.skill}-${run.best_candidate_id}`}
                  type="button"
                  onClick={() => setSelectedRun(run)}
                  className={`px-2.5 py-1 rounded-md border text-xs font-mono-num cursor-pointer ${
                    active ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]" : "border-[var(--border)] text-[var(--ink-muted)]"
                  }`}
                >
                  {run.skill}
                </button>
              );
            })}
          </div>
        </div>
        {selectedRun && (
          <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 flex flex-wrap items-center justify-between gap-2 text-xs font-mono-num">
            <span>
              <strong>{selectedRun.skill}</strong> v{snapshot.version} · {selectedRun.sdk.search} ({selectedRun.objective_mode}) · {selectedRun.candidates_evaluated} candidates · best={JSON.stringify(selectedRun.best_values)}
            </span>
            <button
              type="button"
              onClick={() => setSelectedRun(null)}
              className="text-[var(--ink-faint)] hover:text-[var(--ink)] cursor-pointer"
              aria-label="Close"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
