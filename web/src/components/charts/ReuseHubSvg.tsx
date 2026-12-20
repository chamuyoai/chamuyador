interface Props {
  skillName: string;
  contracts: string[];
  siblings: string[];
  onSelectSkill: (name: string) => void;
}

export function ReuseHubSvg({ skillName, contracts, siblings, onSelectSkill }: Props) {
  const w = 640;
  const h = 230;
  const cx = w / 2;
  const cy = h / 2;
  const left = contracts.slice(0, 5);
  const right = siblings.slice(0, 6);

  return (
    <div className="overflow-x-auto">
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full min-w-[460px]" role="img" aria-label={`Reuse graph for ${skillName}`}>
        {left.map((c, i) => {
          const ly = 36 + i * ((h - 72) / Math.max(1, left.length - 1 || 1));
          return (
            <g key={c}>
              <line x1={188} y1={ly} x2={cx - 66} y2={cy} stroke="var(--border)" strokeWidth={1.3} />
              <text x={180} y={ly + 4} textAnchor="end" fontSize={10.5} fill="var(--ink-muted)" fontFamily="var(--font-mono)">
                {c.replace(".md", "")}
              </text>
              <circle cx={188} cy={ly} r={3.5} fill="var(--pass)" />
            </g>
          );
        })}

        {right.map((s, i) => {
          const ry = 36 + i * ((h - 72) / Math.max(1, right.length - 1 || 1));
          return (
            <g key={s} className="cursor-pointer" onClick={() => onSelectSkill(s)}>
              <line x1={cx + 66} y1={cy} x2={452} y2={ry} stroke="var(--border)" strokeWidth={1.3} />
              <circle cx={452} cy={ry} r={3.5} fill="var(--accent)" />
              <text x={460} y={ry + 4} textAnchor="start" fontSize={11} fill="var(--accent)" fontFamily="var(--font-mono)">
                {s}
              </text>
            </g>
          );
        })}

        <rect x={cx - 66} y={cy - 22} width={132} height={44} rx={8} fill="var(--surface)" stroke="var(--ink)" strokeWidth={1.6} />
        <text x={cx} y={cy + 4} textAnchor="middle" fontSize={11.5} fontWeight={600} fill="var(--ink)" fontFamily="var(--font-mono)">
          {skillName}
        </text>
      </svg>
    </div>
  );
}
