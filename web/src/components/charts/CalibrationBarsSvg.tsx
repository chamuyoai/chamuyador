import type { ValidationProfile } from "../../lib/types";

export function CalibrationBarsSvg({ profiles }: { profiles: ValidationProfile[] }) {
  return (
    <div className="space-y-4">
      {profiles.map((p) => {
        const sat = p.diagnostics.ceiling_saturation_pct;
        const disc = Math.round(p.diagnostics.discrimination_index * 100);
        return (
          <div key={p.id} className="space-y-1.5 border-b paper-rule pb-3 last:border-b-0 last:pb-0">
            <div className="flex flex-wrap items-baseline justify-between gap-2 text-sm">
              <span className="font-medium text-[var(--ink)]">{p.label}</span>
              <span className="font-mono-num text-xs text-[var(--ink-muted)]">
                mean {p.diagnostics.mean} · std {p.diagnostics.std_dev} · pass {p.diagnostics.pass_count}/{p.diagnostics.total}
              </span>
            </div>
            <div className="grid gap-1.5 text-[11px] font-mono-num">
              <div className="flex items-center gap-2">
                <span className="w-24 text-[var(--ink-faint)]">Saturation</span>
                <div className="flex-1 h-2 bg-[var(--surface-subtle)] rounded-full overflow-hidden">
                  <div className="h-full" style={{ width: `${Math.min(100, sat)}%`, background: sat >= 50 ? "var(--warn)" : "var(--pass)" }} />
                </div>
                <span className="w-11 text-right">{sat.toFixed(0)}%</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-24 text-[var(--ink-faint)]">Discrim.</span>
                <div className="flex-1 h-2 bg-[var(--surface-subtle)] rounded-full overflow-hidden">
                  <div className="h-full bg-[var(--accent)]" style={{ width: `${Math.min(100, disc)}%` }} />
                </div>
                <span className="w-11 text-right">{p.diagnostics.discrimination_index.toFixed(2)}</span>
              </div>
            </div>
            <p className="text-xs text-[var(--ink-muted)]">{p.note}</p>
          </div>
        );
      })}
    </div>
  );
}
