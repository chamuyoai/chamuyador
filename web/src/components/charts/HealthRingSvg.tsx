interface Props {
  score: number;
  threshold?: number;
  size?: number;
}

export function HealthRingSvg({ score, threshold = 82, size = 48 }: Props) {
  const stroke = 3.5;
  const r = (size - stroke * 2) / 2;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score));
  const offset = c * (1 - pct / 100);
  const tickAngle = (threshold / 100) * 360 - 90;
  const rad = (tickAngle * Math.PI) / 180;
  const cx = size / 2;
  const cy = size / 2;
  const tx1 = cx + Math.cos(rad) * (r - 4);
  const ty1 = cy + Math.sin(rad) * (r - 4);
  const tx2 = cx + Math.cos(rad) * (r + 4);
  const ty2 = cy + Math.sin(rad) * (r + 4);
  const color = score >= threshold ? "var(--pass)" : score > 62 ? "var(--warn)" : "var(--fail)";

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`Score ${score} of 100`}>
      <circle cx={cx} cy={cy} r={r} fill="none" stroke="var(--border)" strokeWidth={stroke} />
      <circle
        cx={cx}
        cy={cy}
        r={r}
        fill="none"
        stroke={color}
        strokeWidth={stroke}
        strokeDasharray={c}
        strokeDashoffset={offset}
        strokeLinecap="round"
        transform={`rotate(-90 ${cx} ${cy})`}
      />
      <line x1={tx1} y1={ty1} x2={tx2} y2={ty2} stroke="var(--ink)" strokeWidth={1.5} />
      <text
        x={cx}
        y={cy + 4}
        textAnchor="middle"
        className="font-mono-num"
        fontSize={size >= 52 ? 13 : 11}
        fontWeight={600}
        fill="var(--ink)"
      >
        {Math.round(score)}
      </text>
    </svg>
  );
}
