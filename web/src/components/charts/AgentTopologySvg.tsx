import type { InternalAgentProfile } from "../../lib/types";

interface Props {
  agents: InternalAgentProfile[];
  selectedId: string;
  onSelect: (id: string) => void;
}

const NODE_POS: Record<string, [number, number]> = {
  inspector: [96, 102],
  cartographer: [262, 62],
  challenger: [438, 62],
  judge: [626, 98],
  diagnostician: [498, 222],
  optimizer: [314, 232],
  steward: [130, 222],
  frozen_anchors: [696, 222],
};

const EDGES: [string, string][] = [
  ["inspector", "cartographer"],
  ["cartographer", "challenger"],
  ["challenger", "judge"],
  ["judge", "diagnostician"],
  ["diagnostician", "optimizer"],
  ["optimizer", "steward"],
  ["steward", "inspector"],
];

export function AgentTopologySvg({ agents, selectedId, onSelect }: Props) {
  const selected = agents.find((a) => a.id === selectedId);
  const lockTarget = selected?.counterpart_lock;
  const selPos = NODE_POS[selectedId];
  const lockPos = lockTarget ? NODE_POS[lockTarget] : undefined;

  return (
    <div className="overflow-x-auto">
      <svg viewBox="0 0 790 300" className="w-full min-w-[600px]" role="img" aria-label="Chamuyador internal agent inspection ring and frozen counterpart lock">
        <defs>
          <marker id="arrowInk" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 8 5 L 0 9 z" fill="var(--border)" />
          </marker>
          <marker id="arrowLock" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 8 5 L 0 9 z" fill="var(--pass)" />
          </marker>
        </defs>

        {/* Inspection Ring Edges */}
        {EDGES.map(([a, b]) => {
          const [x1, y1] = NODE_POS[a];
          const [x2, y2] = NODE_POS[b];
          const dx = x2 - x1;
          const dy = y2 - y1;
          const len = Math.hypot(dx, dy) || 1;
          const ox = (dx / len) * 58;
          const oy = (dy / len) * 24;
          const hot = selectedId === a || selectedId === b;
          return (
            <line
              key={`${a}-${b}`}
              x1={x1 + ox}
              y1={y1 + oy}
              x2={x2 - ox}
              y2={y2 - oy}
              stroke={hot ? "var(--accent)" : "var(--border)"}
              strokeWidth={hot ? 2 : 1.3}
              markerEnd="url(#arrowInk)"
              opacity={hot ? 0.95 : 0.75}
            />
          );
        })}

        {/* Frozen Counterpart Lock Arc */}
        {selPos && lockPos && (
          <path
            d={`M ${selPos[0]} ${selPos[1] - 24} Q ${(selPos[0] + lockPos[0]) / 2} ${Math.min(selPos[1], lockPos[1]) - 56} ${lockPos[0]} ${lockPos[1] - 24}`}
            fill="none"
            stroke="var(--pass)"
            strokeWidth={1.8}
            strokeDasharray="5 4"
            markerEnd="url(#arrowLock)"
          />
        )}

        {/* Frozen Anchor Node */}
        <g>
          <rect x={630} y={198} width={132} height={48} rx={8} fill="var(--pass-soft)" stroke="var(--pass)" strokeWidth={1.4} strokeDasharray="4 3" />
          <text x={696} y={219} textAnchor="middle" fontSize={10.5} fontWeight={600} fill="var(--pass)" fontFamily="var(--font-mono)">
            frozen_anchors
          </text>
          <text x={696} y={234} textAnchor="middle" fontSize={9.5} fill="var(--ink-muted)" fontFamily="var(--font-mono)">
            immutable golden
          </text>
        </g>

        {/* 7 Strands Agent Nodes */}
        {agents.map((a) => {
          const [cx, cy] = NODE_POS[a.id] ?? [100, 100];
          const isSel = a.id === selectedId;
          const isLock = a.id === lockTarget;
          return (
            <g key={a.id} className="cursor-pointer" onClick={() => onSelect(a.id)}>
              <rect
                x={cx - 64}
                y={cy - 24}
                width={128}
                height={48}
                rx={8}
                fill={isSel ? "var(--accent-soft)" : isLock ? "var(--pass-soft)" : "var(--surface)"}
                stroke={isSel ? "var(--accent)" : isLock ? "var(--pass)" : "var(--ink)"}
                strokeWidth={isSel ? 2.2 : isLock ? 1.8 : 1.1}
              />
              <text x={cx} y={cy - 2} textAnchor="middle" fontSize={11.5} fontWeight={600} fill={isSel ? "var(--accent)" : "var(--ink)"} fontFamily="var(--font-mono)">
                {a.id}
              </text>
              <text x={cx} y={cy + 13} textAnchor="middle" fontSize={9.5} fill="var(--ink-faint)" fontFamily="var(--font-mono)">
                {a.bound_tools.length} tool{a.bound_tools.length === 1 ? "" : "s"}
              </text>
            </g>
          );
        })}

        {/* Legend */}
        <text x={24} y={286} fontSize={10} fill="var(--ink-faint)" fontFamily="var(--font-mono)">
          Solid = Handoff Bus · Dashed emerald = Frozen Counterpart Lock (target cannot grade itself)
        </text>
      </svg>
    </div>
  );
}
