import { useState } from "react";
import type { PhaseInfo, SkillEntry } from "../../lib/types";

interface Props {
  skills: SkillEntry[];
  phases: PhaseInfo[];
  onSelectSkill?: (name: string) => void;
}

/**
 * Zero-overlap bipartite ribbon chart showing how subskills share silent phases.
 * Uses a wide 1120px coordinate frame with a dedicated right-aligned badge column
 * so long phase slugs (e.g. `cultural-and-register-depth`, `clarity-and-flexibility-first`)
 * can never collide with the stage/reuse count pill (`P2 · ×3`).
 */
export function SharedPhaseRibbonChart({ skills, phases, onSelectSkill }: Props) {
  const [hoverSkill, setHoverSkill] = useState<string | null>(null);
  const [hoverPhase, setHoverPhase] = useState<string | null>(null);

  const sharedPhases = phases
    .filter((p) => p.used_by.length >= 2)
    .sort((a, b) => b.used_by.length - a.used_by.length || a.id.localeCompare(b.id));

  if (!skills.length || !sharedPhases.length) {
    return null;
  }

  const width = 1120;
  const rowH = 38;
  const padTop = 44;
  const padBottom = 26;
  const rows = Math.max(skills.length, sharedPhases.length);
  const height = rows * rowH + padTop + padBottom;

  const leftX = 216;
  const rightX = 636;
  const badgeRightX = width - 16;

  const yPos = (idx: number, total: number) =>
    total <= 1 ? padTop + (height - padTop - padBottom) / 2 : padTop + idx * ((height - padTop - padBottom) / (total - 1));

  return (
    <div className="overflow-x-auto">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full min-w-[780px] h-auto"
        role="img"
        aria-label="How subskills tie together via shared silent phases"
      >
        {/* Column Headers */}
        <text
          x={leftX - 12}
          y={22}
          textAnchor="end"
          fontSize={11}
          fontWeight={600}
          fill="var(--ink-faint)"
          letterSpacing="0.08em"
          fontFamily="var(--font-mono)"
        >
          SUBSKILLS ({skills.length})
        </text>
        <text
          x={rightX + 14}
          y={22}
          textAnchor="start"
          fontSize={11}
          fontWeight={600}
          fill="var(--ink-faint)"
          letterSpacing="0.08em"
          fontFamily="var(--font-mono)"
        >
          SHARED SILENT PHASES ({sharedPhases.length})
        </text>
        <text
          x={badgeRightX}
          y={22}
          textAnchor="end"
          fontSize={11}
          fontWeight={600}
          fill="var(--ink-faint)"
          letterSpacing="0.08em"
          fontFamily="var(--font-mono)"
        >
          STAGE · REUSE
        </text>

        {/* Bezier Ribbons */}
        {skills.map((s, si) => {
          const sy = yPos(si, skills.length);
          return sharedPhases.map((p, pi) => {
            if (!s.phases.includes(p.id)) return null;
            const py = yPos(pi, sharedPhases.length);
            const active = hoverSkill === s.name || hoverPhase === p.id;
            const dimmed = Boolean((hoverSkill || hoverPhase) && !active);
            const mid = (leftX + rightX) / 2;
            return (
              <path
                key={`${s.name}-${p.id}`}
                d={`M ${leftX} ${sy} C ${mid} ${sy}, ${mid} ${py}, ${rightX} ${py}`}
                fill="none"
                stroke={active ? "var(--accent)" : "var(--border)"}
                strokeWidth={active ? 2.4 : 1.25}
                opacity={dimmed ? 0.14 : active ? 0.96 : 0.65}
              />
            );
          });
        })}

        {/* Left Nodes: Subskills */}
        {skills.map((s, si) => {
          const sy = yPos(si, skills.length);
          const isHot = hoverSkill === s.name || (hoverPhase ? s.phases.includes(hoverPhase) : false);
          return (
            <g
              key={s.name}
              className="cursor-pointer"
              onMouseEnter={() => setHoverSkill(s.name)}
              onMouseLeave={() => setHoverSkill(null)}
              onClick={() => onSelectSkill?.(s.name)}
            >
              <circle cx={leftX} cy={sy} r={isHot ? 5.5 : 4} fill={isHot ? "var(--accent)" : "var(--ink)"} />
              <text
                x={leftX - 14}
                y={sy + 4}
                textAnchor="end"
                fontSize={12.5}
                fontWeight={isHot ? 600 : 500}
                fill={isHot ? "var(--accent)" : "var(--ink)"}
                fontFamily="var(--font-mono)"
              >
                {s.name}
              </text>
            </g>
          );
        })}

        {/* Right Nodes: Shared Silent Phases + Non-Overlapping Right-Aligned Badge Column */}
        {sharedPhases.map((p, pi) => {
          const py = yPos(pi, sharedPhases.length);
          const isHot =
            hoverPhase === p.id || (hoverSkill ? p.used_by.includes(hoverSkill) : false);
          const stageLabel = (p.primitive || "P2").slice(0, 2).toUpperCase();
          const badgeText = `${stageLabel} · ×${p.used_by.length}`;
          return (
            <g
              key={p.id}
              className="cursor-pointer"
              onMouseEnter={() => setHoverPhase(p.id)}
              onMouseLeave={() => setHoverPhase(null)}
            >
              <circle cx={rightX} cy={py} r={isHot ? 5.5 : 4} fill={isHot ? "var(--accent)" : "var(--ink-muted)"} />
              <text
                x={rightX + 14}
                y={py + 4}
                textAnchor="start"
                fontSize={12.5}
                fontWeight={isHot ? 600 : 400}
                fill={isHot ? "var(--ink)" : "var(--ink-muted)"}
                fontFamily="var(--font-mono)"
              >
                {p.id}
              </text>
              {/* Dedicated pill badge column anchored at right edge — zero collision with phase slug */}
              <rect
                x={badgeRightX - 78}
                y={py - 11}
                width={78}
                height={22}
                rx={11}
                fill={isHot ? "var(--accent-soft)" : "var(--bg)"}
                stroke={isHot ? "var(--accent)" : "var(--border)"}
                strokeWidth={1}
              />
              <text
                x={badgeRightX - 39}
                y={py + 4}
                textAnchor="middle"
                fontSize={11}
                fontWeight={600}
                fill={isHot ? "var(--accent)" : "var(--ink-muted)"}
                fontFamily="var(--font-mono)"
              >
                {badgeText}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
