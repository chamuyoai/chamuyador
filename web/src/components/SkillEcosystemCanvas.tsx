import { useMemo } from "react";
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  MiniMap,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useViewport,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/style.css";
import { ArrowRight, Wrench } from "lucide-react";
import { layoutDagreGraph } from "../lib/dagreLayout";
import type { Snapshot } from "../lib/types";

interface SkillNodeData extends Record<string, unknown> {
  name: string;
  aim: string;
  version: string;
  score: number;
  lift: number;
  runs: number;
  color: string;
  tint: string;
  isRoot?: boolean;
  thumb?: string | null;
  onSelect: (name: string) => void;
}

interface MissingCapNodeData extends Record<string, unknown> {
  title: string;
  skill: string;
  onSelect: (name: string) => void;
}

function SkillGraphNode({ data }: NodeProps<Node<SkillNodeData>>) {
  const { zoom } = useViewport();
  const showMeso = zoom >= 0.85;

  return (
    <div
      onClick={() => data.onSelect(data.name)}
      style={{
        borderColor: data.isRoot ? data.color : undefined,
        boxShadow: "0 12px 28px -12px rgba(45, 34, 22, 0.14), 0 2px 6px -2px rgba(45, 34, 22, 0.06)",
      }}
      className={`w-[242px] rounded-2xl border bg-[var(--surface)]/95 backdrop-blur overflow-hidden hover:-translate-y-0.5 hover:shadow-xl transition duration-200 cursor-pointer group ${
        data.isRoot ? "border-2" : "border-[var(--border)] hover:border-[var(--ink)]"
      }`}
    >
      <Handle type="target" position={Position.Left} style={{ background: data.color }} className="!w-2.5 !h-2.5 !border-2 !border-white" />

      {/* Luminous Risograph Accent Header Strip */}
      <div className="h-1.5 w-full" style={{ backgroundColor: data.color }} />

      {/* Visual Media Preview Strip (Warm Studio Mat, Zero Black!) */}
      {data.thumb ? (
        <div className="h-24 w-full bg-[#efe8dd] overflow-hidden border-b border-[var(--border-soft)] relative">
          <img
            src={data.thumb}
            alt={data.name}
            className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
          />
          <span className="absolute bottom-2 right-2 px-2 py-0.5 rounded-full bg-white/90 text-[#1c1917] shadow-sm text-[9px] font-mono-num font-semibold backdrop-blur">
            visual wipe →
          </span>
        </div>
      ) : data.name === "bass-practice" ? (
        <div
          className="h-16 w-full border-b border-[var(--border-soft)] px-3 flex items-center"
          style={{ background: "linear-gradient(90deg, #f3e5cc 0%, #e7cfa8 100%)" }}
        >
          <svg viewBox="0 0 220 44" className="w-full h-11">
            <rect x="6" y="4" width="4" height="36" fill="#fffaf0" rx="1" />
            {[46, 94, 142, 190].map((x) => (
              <line key={x} x1={x} y1="4" x2={x} y2="40" stroke="#a68a64" strokeWidth="1.5" />
            ))}
            {[10, 18, 26, 34].map((y, idx) => (
              <line key={y} x1="6" y1={y} x2="214" y2={y} stroke="#785a3d" strokeWidth={0.9 + idx * 0.35} />
            ))}
            <circle cx="26" cy="34" r="5" fill="#047857" stroke="#fff" strokeWidth="1.2" />
            <circle cx="118" cy="34" r="5" fill="#c2410c" stroke="#fff" strokeWidth="1.2" />
            <circle cx="70" cy="26" r="5" fill="#b45309" stroke="#fff" strokeWidth="1.2" />
            <circle cx="166" cy="18" r="5" fill="#047857" stroke="#fff" strokeWidth="1.2" />
          </svg>
        </div>
      ) : data.name === "regional-es-en" ? (
        <div
          className="h-16 w-full border-b border-[var(--border-soft)] px-2.5 flex items-center gap-1 flex-wrap overflow-hidden"
          style={{ background: "linear-gradient(135deg, #f0f9ff 0%, #fefce8 100%)" }}
        >
          {[
            { c: "AR", w: "palta", col: "#4338ca" },
            { c: "CA", w: "ayote", col: "#d97706" },
            { c: "MX", w: "elote", col: "#047857" },
            { c: "CO", w: "ahuyama", col: "#0369a1" },
          ].map((x) => (
            <span
              key={x.c}
              className="text-[9px] font-mono-num px-2 py-0.5 rounded-full bg-white/95 border border-[var(--border)] shadow-xs inline-flex items-center gap-1 text-[#1c1917]"
            >
              <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: x.col }} />
              <strong>{x.c}</strong> {x.w}
            </span>
          ))}
        </div>
      ) : data.name === "story-sparks" ? (
        <div
          className="h-16 w-full border-b border-[var(--border-soft)] px-2.5 flex items-center gap-1 flex-wrap overflow-hidden"
          style={{ background: "linear-gradient(135deg, #faf5ff 0%, #fff7ed 100%)" }}
        >
          {[
            { n: "#1", t: "Farce × Customs", col: "#9333ea" },
            { n: "#2", t: "Receipt × Subway", col: "#c2410c" },
            { n: "#3", t: "Fable × Monsoon", col: "#047857" },
            { n: "#4", t: "Heist × Timpani", col: "#0369a1" },
          ].map((x) => (
            <span
              key={x.n}
              className="text-[9px] font-mono-num px-1.5 py-0.5 rounded-full bg-white/95 border border-[var(--border)] shadow-xs inline-flex items-center gap-1 text-[#1c1917]"
            >
              <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: x.col }} />
              <strong>{x.n}</strong> {x.t}
            </span>
          ))}
        </div>
      ) : null}

      <div className="p-3.5 space-y-1.5" style={{ backgroundColor: data.isRoot ? data.tint : undefined }}>
        <div className="flex items-center justify-between gap-1.5">
          <span className="font-display text-base font-semibold text-[var(--ink)] truncate">{data.name}</span>
          <span
            className="font-mono-num text-[10px] font-semibold px-2 py-0.5 rounded-full shrink-0"
            style={{ backgroundColor: data.tint, color: data.color }}
          >
            {data.score} · +{data.lift}
          </span>
        </div>

        {/* Semantic Zoom Meso Tier: reveals aim & quick drill-down */}
        {showMeso && (
          <div className="flex items-center justify-between gap-2 text-[10px] font-mono-num text-[var(--ink-faint)] pt-1.5 border-t paper-rule">
            <span className="truncate">{data.aim}</span>
            <span className="inline-flex items-center gap-0.5 font-sans font-semibold shrink-0" style={{ color: data.color }}>
              explore <ArrowRight className="w-3 h-3" />
            </span>
          </div>
        )}
      </div>

      <Handle type="source" position={Position.Right} style={{ background: data.color }} className="!w-2.5 !h-2.5 !border-2 !border-white" />
    </div>
  );
}

function MissingCapNode({ data }: NodeProps<Node<MissingCapNodeData>>) {
  return (
    <div
      onClick={() => data.onSelect(data.skill)}
      className="w-[210px] rounded-xl border border-dashed border-amber-500/70 bg-[var(--surface)] p-3 shadow-sm hover:border-amber-500 transition cursor-pointer"
    >
      <Handle type="target" position={Position.Left} className="!bg-amber-500 !w-2 !h-2" />
      <div className="flex items-center gap-1.5 text-[9px] font-mono-num uppercase text-amber-600 font-semibold">
        <Wrench className="w-3 h-3" /> Can't Do Yet
      </div>
      <div className="text-xs font-medium text-[var(--ink)] mt-1 leading-snug">{data.title}</div>
    </div>
  );
}

const NODE_TYPES = {
  skillNode: SkillGraphNode,
  missingCap: MissingCapNode,
};

const PALETTE: Record<string, { aim: string; color: string; tint: string }> = {
  chamuyo: { aim: "main-flow", color: "#4338ca", tint: "#eef2ff" },
  deslopify: { aim: "faithful-craft", color: "#c2410c", tint: "#fff7ed" },
  "comic-pages": { aim: "creative-imagination", color: "#047857", tint: "#ecfdf5" },
  "bass-practice": { aim: "human-practice", color: "#b45309", tint: "#fffbeb" },
  "regional-es-en": { aim: "accuracy-and-divergence", color: "#0369a1", tint: "#f0f9ff" },
  "story-sparks": { aim: "divergent-ideation", color: "#9333ea", tint: "#faf5ff" },
};

interface CanvasProps {
  snapshot: Snapshot;
  onSelectSkill: (name: string) => void;
}

function InnerEcosystemCanvas({ snapshot, onSelectSkill }: CanvasProps) {
  const { nodes, edges } = useMemo(() => {
    const v3 = snapshot.validation_lab.profiles.find((p) => p.id === "v3-gqm-calibrated");
    const v3Map = new Map((v3?.scores ?? []).map((s) => [s.skill, Math.round(s.score)]));
    const runMap = new Map(snapshot.strands_runs.map((r) => [r.skill, r.candidates_evaluated]));
    const avgDelta = snapshot.capacities.length
      ? Math.round(
          snapshot.capacities.reduce((acc, c) => acc + (c.present - c.no_skill), 0) / snapshot.capacities.length
        )
      : 32;

    const rawNodes: Node[] = [
      {
        id: "chamuyo",
        type: "skillNode",
        position: { x: 0, y: 0 },
        style: { width: 242, height: 92 },
        data: {
          name: "chamuyo",
          aim: PALETTE.chamuyo.aim,
          color: PALETTE.chamuyo.color,
          tint: PALETTE.chamuyo.tint,
          version: snapshot.catalog.core.version,
          score: 89,
          lift: avgDelta,
          runs: runMap.get("chamuyo") ?? 0,
          isRoot: true,
          thumb: null,
          onSelect: onSelectSkill,
        },
      },
    ];

    const rawEdges: Edge[] = [];

    for (const s of snapshot.catalog.skills) {
      const sc = v3Map.get(s.name) ?? 86;
      const pal = PALETTE[s.name] ?? { aim: s.category, color: "#047857", tint: "#ecfdf5" };
      const thumb =
        s.name === "deslopify"
          ? "/deslopify/poster-after.jpg"
          : s.name === "comic-pages"
            ? "/deslopify/comic-after.jpg"
            : null;
      const h = thumb ? 174 : s.name === "bass-practice" || s.name === "regional-es-en" || s.name === "story-sparks" ? 148 : 94;

      rawNodes.push({
        id: s.name,
        type: "skillNode",
        position: { x: 0, y: 0 },
        style: { width: 242, height: h },
        data: {
          name: s.name,
          aim: pal.aim,
          color: pal.color,
          tint: pal.tint,
          version: s.version,
          score: sc,
          lift: avgDelta,
          runs: runMap.get(s.name) ?? 0,
          thumb,
          onSelect: onSelectSkill,
        },
      });

      rawEdges.push({
        id: `chamuyo->${s.name}`,
        source: "chamuyo",
        target: s.name,
        animated: true,
        style: { stroke: pal.color, strokeWidth: 2.2, opacity: 0.72 },
        markerEnd: { type: MarkerType.ArrowClosed, color: pal.color, width: 15, height: 15 },
      });
    }

    // Missing capabilities attached directly as dashed amber nodes on the spatial graph
    const missingCaps = [
      { id: "cap-watermarks", skill: "deslopify", title: "Remove watermarks & pixel inpaint" },
      { id: "cap-lyria-audio", skill: "bass-practice", title: "Direct Lyria audio stem playback" },
      { id: "cap-bedrock", skill: "chamuyo", title: "Unlock 1 live Bedrock judge model" },
    ];
    for (const cap of missingCaps) {
      rawNodes.push({
        id: cap.id,
        type: "missingCap",
        position: { x: 0, y: 0 },
        style: { width: 210, height: 74 },
        data: { title: cap.title, skill: cap.skill, onSelect: onSelectSkill },
      });
      rawEdges.push({
        id: `${cap.skill}->${cap.id}`,
        source: cap.skill,
        target: cap.id,
        style: { stroke: "#d97706", strokeWidth: 1.5, strokeDasharray: "5 4" },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#d97706", width: 12, height: 12 },
      });
    }

    return layoutDagreGraph(rawNodes, rawEdges, { direction: "LR", ranksep: 96, nodesep: 28 });
  }, [snapshot, onSelectSkill]);

  return (
    <div className="h-[580px] w-full rounded-2xl border border-[var(--border)] studio-canvas-bg overflow-hidden relative shadow-sm">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={NODE_TYPES}
        fitView
        fitViewOptions={{ padding: 0.14 }}
        minZoom={0.45}
        maxZoom={1.7}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={24} size={1.2} color="#d6cbb9" />
        <Controls showInteractive={false} />
        <MiniMap
          pannable
          zoomable
          nodeColor={(n) => (n.type === "missingCap" ? "#d97706" : n.id === "chamuyo" ? "#6366f1" : "#059669")}
          maskColor="rgba(0,0,0,0.08)"
          style={{ borderRadius: 10, border: "1px solid var(--border)" }}
        />
      </ReactFlow>

      {/* Subtle Floating Spatial Legend */}
      <div className="absolute top-3 left-3 z-10 px-3 py-1.5 rounded-full bg-[var(--surface)]/90 backdrop-blur border border-[var(--border)] text-[11px] font-mono-num text-[var(--ink-muted)] flex items-center gap-3 pointer-events-none">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-[#6366f1]" /> Main Flow
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-[#059669]" /> Subskills (click to explore)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-[#d97706]" /> Can't Do Yet
        </span>
      </div>
    </div>
  );
}

export function SkillEcosystemCanvas(props: CanvasProps) {
  return (
    <ReactFlowProvider>
      <InnerEcosystemCanvas {...props} />
    </ReactFlowProvider>
  );
}
