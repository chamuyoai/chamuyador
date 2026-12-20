import { useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { MessageSquarePlus } from "lucide-react";
import type { Snapshot } from "../lib/types";

type PhaseItem = Snapshot["catalog"]["phases"][number];

interface Props {
  skillName: string;
  phaseIds: string[];
  allPhases: PhaseItem[];
  onAddOpinion?: (text: string, skill: string) => void;
}

const CHUNK_ORDER = ["ideation", "design", "generation", "critique", "evolution"] as const;
type ChunkId = (typeof CHUNK_ORDER)[number];

const CHUNK_META: Record<ChunkId, { label: string; accent: string }> = {
  ideation: { label: "Ideation", accent: "#6366f1" },
  design: { label: "Design", accent: "#0ea5e9" },
  generation: { label: "Generation", accent: "#d97706" },
  critique: { label: "Critique", accent: "#059669" },
  evolution: { label: "Evolution", accent: "#8b5cf6" },
};

function inferChunk(id: string): ChunkId {
  const low = id.toLowerCase();
  if (/(shadow|runtime-tier|gravity|route|dialect|adaptive-research|cultural|ideation-collision|idea-micro)/.test(low)) return "ideation";
  if (/(infer|commit|anchor|before-core|fragment|spec-and-freedom|clarity-and-flexibility|art-is-story)/.test(low)) return "design";
  if (/(creative-drive|modality|medium-truth|panel|lettering|expand|anti-repetition|slop-forensic|burst|noun-swap|five-policy)/.test(low)) return "generation";
  if (/(critic|qa|subtraction|friction|premortem|prune|honest-unknowns|repair|replay|diagnose|conversation-track)/.test(low)) return "critique";
  return "evolution";
}

export function PhaseFlowView({ skillName, phaseIds, allPhases, onAddOpinion }: Props) {
  const phaseMap = useMemo(() => new Map(allPhases.map((p) => [p.id, p])), [allPhases]);
  const [selectedId, setSelectedId] = useState<string>(phaseIds[0] ?? "");
  const [note, setNote] = useState("");

  const { nodes, edges } = useMemo(() => {
    const grouped = CHUNK_ORDER.map((chunkId) => ({
      chunkId,
      ...CHUNK_META[chunkId],
      items: phaseIds.filter((pid) => inferChunk(pid) === chunkId),
    })).filter((g) => g.items.length > 0);

    const builtNodes: Node[] = [];
    const builtEdges: Edge[] = [];
    let prevColLastIds: string[] = [];

    grouped.forEach((col, colIdx) => {
      const x = colIdx * 276 + 20;
      // Macro chunk header node
      builtNodes.push({
        id: `hdr-${col.chunkId}`,
        position: { x, y: 12 },
        draggable: false,
        selectable: false,
        data: { label: col.label.toUpperCase() },
        style: {
          width: 232,
          padding: "5px 10px",
          borderRadius: 999,
          fontSize: 10,
          fontWeight: 700,
          letterSpacing: "0.1em",
          textAlign: "center",
          background: col.accent,
          color: "#ffffff",
          border: "none",
        },
      });

      const currentColIds: string[] = [];
      col.items.forEach((pid, rowIdx) => {
        const y = 62 + rowIdx * 66;
        const p = phaseMap.get(pid);
        const isSel = pid === selectedId;
        currentColIds.push(pid);
        builtNodes.push({
          id: pid,
          position: { x, y },
          sourcePosition: Position.Right,
          targetPosition: Position.Left,
          data: {
            label: (
              <div className="text-left leading-tight">
                <div className="font-mono text-[11px] font-semibold">{pid}</div>
                <div className="text-[10px] opacity-65 mt-0.5">{p ? `${p.words}w` : "phase"}</div>
              </div>
            ),
          },
          style: {
            width: 232,
            padding: "8px 11px",
            borderRadius: 10,
            border: isSel ? `2px solid ${col.accent}` : "1px solid var(--border)",
            background: "var(--surface)",
            color: "var(--ink)",
            boxShadow: isSel ? `0 0 0 3px ${col.accent}25` : "0 1px 2px rgba(0,0,0,0.06)",
            cursor: "pointer",
          },
        });
      });

      // Connect previous stage to current stage cleanly
      if (prevColLastIds.length > 0 && currentColIds.length > 0) {
        const src = prevColLastIds[0];
        currentColIds.forEach((tgt) => {
          builtEdges.push({
            id: `${src}->${tgt}`,
            source: src,
            target: tgt,
            animated: true,
            style: { stroke: col.accent, strokeWidth: 1.6, opacity: 0.75 },
            markerEnd: { type: MarkerType.ArrowClosed, color: col.accent, width: 14, height: 14 },
          });
        });
      }
      prevColLastIds = currentColIds;
    });

    return { nodes: builtNodes, edges: builtEdges };
  }, [phaseIds, phaseMap, selectedId]);

  const activePhase = phaseMap.get(selectedId);

  const submitNote = () => {
    if (!note.trim() || !onAddOpinion) return;
    onAddOpinion(`[phase:${selectedId}] ${note.trim()}`, skillName);
    setNote("");
  };

  return (
    <div className="space-y-3">
      {/* Interactive React Flow Canvas — Sunlit Studio Parchment */}
      <div className="h-[360px] w-full rounded-2xl border border-[var(--border)] studio-canvas-bg overflow-hidden shadow-sm">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodeClick={(_e, node) => {
            if (!node.id.startsWith("hdr-")) setSelectedId(node.id);
          }}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          proOptions={{ hideAttribution: true }}
        >
          <Background gap={22} size={1.2} color="#d6cbb9" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>

      {/* Compact Selected Node Bar (Zero text wall — expand only if clicked) */}
      {selectedId && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: CHUNK_META[inferChunk(selectedId)].accent }}
              />
              <span className="font-mono-num text-xs font-semibold text-[var(--ink)]">{selectedId}</span>
              <span className="text-[11px] text-[var(--ink-faint)]">
                {CHUNK_META[inferChunk(selectedId)].label}
                {activePhase ? ` · ${activePhase.words}w` : ""}
              </span>
            </div>
            {activePhase?.body && (
              <details className="text-xs">
                <summary className="cursor-pointer text-[var(--accent)] font-medium select-none">Inspect rules</summary>
                <pre className="mt-2 p-3 rounded-lg bg-[var(--surface)] border border-[var(--border)] text-[11px] font-mono-num whitespace-pre-wrap max-h-48 overflow-y-auto">
                  {activePhase.body}
                </pre>
              </details>
            )}
          </div>
          {onAddOpinion && (
            <div className="flex gap-2">
              <input
                type="text"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && submitNote()}
                placeholder={`Suggest a change to ${selectedId}…`}
                className="flex-1 min-h-[34px] px-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] text-xs"
              />
              <button
                type="button"
                onClick={submitNote}
                className="min-h-[34px] px-3 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-xs font-medium inline-flex items-center gap-1 cursor-pointer shrink-0"
              >
                <MessageSquarePlus className="w-3.5 h-3.5" /> Save
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
