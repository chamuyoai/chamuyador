import { useRef, useState } from "react";
import { Globe2, MoveHorizontal, Play, Square, Volume2 } from "lucide-react";
import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import type { Snapshot } from "../lib/types";

interface Props {
  skillName: string;
  snapshot: Snapshot;
}

/* ---------- 1. Interactive Image Wipe Slider (Deslopify & Comic-Pages) ---------- */
function ImageCompareWipe({
  title,
  beforeSrc,
  noSkillSrc,
  afterSrc,
}: {
  title: string;
  beforeSrc: string;
  noSkillSrc: string;
  afterSrc: string;
}) {
  const [leftMode, setLeftMode] = useState<"before" | "noskill">("before");
  const [pos, setPos] = useState(50);
  const leftSrc = leftMode === "before" ? beforeSrc : noSkillSrc;
  const leftLabel = leftMode === "before" ? "Original Input" : "Without Skill";

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">{title}</div>
        <div className="inline-flex rounded-lg border border-[var(--border)] bg-[var(--bg)] p-0.5 text-[11px] font-mono-num">
          <button
            type="button"
            onClick={() => setLeftMode("before")}
            className={`px-2.5 py-1 rounded-md cursor-pointer transition ${
              leftMode === "before" ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"
            }`}
          >
            Original vs With Skill
          </button>
          <button
            type="button"
            onClick={() => setLeftMode("noskill")}
            className={`px-2.5 py-1 rounded-md cursor-pointer transition ${
              leftMode === "noskill" ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"
            }`}
          >
            No-Skill vs With Skill
          </button>
        </div>
      </div>

      {/* Interactive Wipe Viewport — Warm Sunlit Museum Mat (Zero Black!) */}
      <div className="relative w-full aspect-[16/10] sm:aspect-[16/9] rounded-2xl overflow-hidden border border-[var(--border)] bg-[#efe8dc] shadow-inner select-none">
        {/* Right (With Skill) full base image */}
        <img
          src={afterSrc}
          alt="With Chamuyo Skill output"
          className="absolute inset-0 w-full h-full object-contain p-2 sm:p-3"
          draggable={false}
        />
        {/* Left (Original or No-Skill) clipped dynamically */}
        <div
          className="absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}
        >
          <img
            src={leftSrc}
            alt={leftLabel}
            className="absolute inset-0 w-full h-full object-contain p-2 sm:p-3"
            draggable={false}
          />
        </div>

        {/* Crisp Vermilion-Tinted Porcelain Divider Line + Handle */}
        <div
          className="absolute top-0 bottom-0 w-0.5 bg-white shadow-[0_0_12px_rgba(28,25,23,0.45)] pointer-events-none"
          style={{ left: `${pos}%` }}
        >
          <div className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-9 h-9 rounded-full bg-white text-[#c2410c] border-2 border-[#c2410c]/30 shadow-lg flex items-center justify-center">
            <MoveHorizontal className="w-4 h-4" />
          </div>
        </div>

        {/* Frosted Porcelain Corner Labels */}
        <span className="absolute top-3 left-3 px-3 py-1 rounded-full bg-white/90 text-[#1c1917] border border-[#e2d9cb] shadow-xs text-[11px] font-mono-num font-medium backdrop-blur">
          {leftLabel}
        </span>
        <span className="absolute top-3 right-3 px-3 py-1 rounded-full bg-[#ecfdf5]/95 text-[#047857] border border-[#a7f3d0] shadow-xs text-[11px] font-mono-num font-semibold backdrop-blur">
          With Skill
        </span>

        {/* Invisible range overlay for effortless drag & touch */}
        <input
          type="range"
          min={2}
          max={98}
          value={pos}
          onChange={(e) => setPos(Number(e.target.value))}
          aria-label="Drag to compare visual outputs"
          className="absolute inset-0 w-full h-full opacity-0 cursor-ew-resize"
        />
      </div>
    </div>
  );
}

/* ---------- 2. Interactive Regional Execution Map (regional-es-en) ---------- */
interface RegionalItem {
  id: string;
  emoji: string;
  english: string;
  noSkill: string;
  regions: Array<{
    code: string;
    name: string;
    word: string;
    example: string;
    x: number;
    y: number;
    color: string;
  }>;
}

const REGIONAL_ITEMS: RegionalItem[] = [
  {
    id: "squash",
    emoji: "🎃",
    english: "Squash / Pumpkin",
    noSkill: "calabaza (single flat gloss)",
    regions: [
      { code: "MX", name: "Mexico", word: "calabaza", example: "Sopa de calabaza", x: 18, y: 28, color: "#059669" },
      { code: "CA", name: "Central America", word: "ayote", example: "Ayote en miel", x: 28, y: 44, color: "#d97706" },
      { code: "CO", name: "Colombia / Andes", word: "ahuyama", example: "Crema de ahuyama", x: 40, y: 55, color: "#0ea5e9" },
      { code: "AR", name: "Argentina / Rioplatense", word: "zapallo / anco", example: "Puré de zapallo", x: 47, y: 84, color: "#6366f1" },
      { code: "ES", name: "Spain", word: "calabaza", example: "Crema de calabaza", x: 80, y: 22, color: "#e11d48" },
    ],
  },
  {
    id: "avocado",
    emoji: "🥑",
    english: "Avocado",
    noSkill: "aguacate (misses Southern Cone)",
    regions: [
      { code: "MX", name: "Mexico", word: "aguacate", example: "Un aguacate maduro", x: 18, y: 28, color: "#059669" },
      { code: "CA", name: "Central America", word: "aguacate", example: "Tortilla con aguacate", x: 28, y: 44, color: "#d97706" },
      { code: "CO", name: "Colombia / Peru", word: "aguacate / palta", example: "Ensalada con aguacate", x: 40, y: 55, color: "#0ea5e9" },
      { code: "AR", name: "Argentina / Chile", word: "palta", example: "Tostada con palta", x: 47, y: 84, color: "#6366f1" },
      { code: "ES", name: "Spain", word: "aguacate", example: "Tostada de aguacate", x: 80, y: 22, color: "#e11d48" },
    ],
  },
  {
    id: "green-beans",
    emoji: "🫛",
    english: "Green Beans",
    noSkill: "judías verdes (Spain default)",
    regions: [
      { code: "MX", name: "Mexico", word: "ejotes", example: "Ejotes salteados", x: 18, y: 28, color: "#059669" },
      { code: "CA", name: "Central America", word: "ejotes / vainicas", example: "Picadillo de vainicas", x: 28, y: 44, color: "#d97706" },
      { code: "CO", name: "Colombia", word: "habichuelas", example: "Arroz con habichuelas", x: 40, y: 55, color: "#0ea5e9" },
      { code: "AR", name: "Argentina", word: "chauchas", example: "Ensalada de chauchas", x: 47, y: 84, color: "#6366f1" },
      { code: "ES", name: "Spain", word: "judías verdes", example: "Judías verdes con jamón", x: 80, y: 22, color: "#e11d48" },
    ],
  },
  {
    id: "corn",
    emoji: "🌽",
    english: "Corn on the Cob",
    noSkill: "maíz (misses market words)",
    regions: [
      { code: "MX", name: "Mexico", word: "elote", example: "Elote con limón", x: 18, y: 28, color: "#059669" },
      { code: "CA", name: "Central America", word: "elote", example: "Atol de elote", x: 28, y: 44, color: "#d97706" },
      { code: "CO", name: "Colombia", word: "mazorca", example: "Mazorca asada", x: 40, y: 55, color: "#0ea5e9" },
      { code: "AR", name: "Argentina / Andes", word: "choclo", example: "Humita de choclo", x: 47, y: 84, color: "#6366f1" },
      { code: "ES", name: "Spain", word: "mazorca / maíz", example: "Mazorca a la brasa", x: 80, y: 22, color: "#e11d48" },
    ],
  },
  {
    id: "torta",
    emoji: "🍰",
    english: "False Friend: 'torta'",
    noSkill: "cake (wrong in Mexico!)",
    regions: [
      { code: "MX", name: "Mexico", word: "pressed sandwich", example: "Torta de milanesa", x: 18, y: 28, color: "#059669" },
      { code: "CA", name: "Central America", word: "flatbread / cake", example: "Torta de huevo / pastel", x: 28, y: 44, color: "#d97706" },
      { code: "CO", name: "Colombia", word: "cake", example: "Torta de chocolate", x: 40, y: 55, color: "#0ea5e9" },
      { code: "AR", name: "Argentina", word: "cake", example: "Torta de cumpleaños", x: 47, y: 84, color: "#6366f1" },
      { code: "ES", name: "Spain", word: "flatbread / slap", example: "Torta de aceite", x: 80, y: 22, color: "#e11d48" },
    ],
  },
];

function RegionalExecutionVisual() {
  const [selectedId, setSelectedId] = useState("squash");
  const [activeRegion, setActiveRegion] = useState("AR");
  const item = REGIONAL_ITEMS.find((x) => x.id === selectedId) ?? REGIONAL_ITEMS[0];
  const focused = item.regions.find((r) => r.code === activeRegion) ?? item.regions[0];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
          <Globe2 className="w-4 h-4 text-[var(--accent)]" />
          <span>Regional Prompt Execution (Not 1-to-1)</span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {REGIONAL_ITEMS.map((it) => (
            <button
              key={it.id}
              type="button"
              onClick={() => setSelectedId(it.id)}
              className={`px-2.5 py-1 rounded-full text-xs border cursor-pointer transition ${
                it.id === selectedId
                  ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]"
                  : "border-[var(--border)] bg-[var(--bg)] text-[var(--ink-muted)] hover:border-[var(--ink)]"
              }`}
            >
              {it.emoji} {it.english}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Sunlit Illustrated Atlas Region Board */}
        <div
          className="lg:col-span-8 relative h-[290px] rounded-2xl border border-[var(--border)] overflow-hidden p-3"
          style={{
            background: "linear-gradient(150deg, #eef6fa 0%, #f7f3e8 55%, #eef7f1 100%)",
          }}
        >
          {/* Warm Stylized Landmass Silhouettes & Botanical Arcs */}
          <svg className="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 100 100" preserveAspectRatio="none">
            {/* Soft warm sand landmass shapes (Mexico/CA -> South America + Iberia) */}
            <path d="M 8 18 Q 22 15 28 34 Q 33 44 37 49 Q 26 48 16 36 Z" fill="#e6decb" opacity="0.72" />
            <path d="M 35 48 Q 52 46 58 64 Q 54 88 44 95 Q 38 78 34 62 Z" fill="#e2d9c3" opacity="0.78" />
            <path d="M 73 14 Q 87 12 91 26 Q 82 32 72 26 Z" fill="#e6decb" opacity="0.72" />
            <path d="M 18 28 Q 32 45 47 84" fill="none" stroke="#4338ca" strokeWidth="0.55" strokeDasharray="1.8 1.8" opacity="0.55" />
            <path d="M 28 44 Q 56 24 80 22" fill="none" stroke="#be123c" strokeWidth="0.45" strokeDasharray="1.8 1.8" opacity="0.5" />
          </svg>

          {item.regions.map((r) => {
            const isSel = r.code === focused.code;
            return (
              <button
                key={r.code}
                type="button"
                onClick={() => setActiveRegion(r.code)}
                style={{ left: `${r.x}%`, top: `${r.y}%` }}
                className={`absolute -translate-x-1/2 -translate-y-1/2 px-2.5 py-1.5 rounded-xl border text-left transition cursor-pointer shadow-sm ${
                  isSel
                    ? "scale-110 z-20 bg-[var(--surface)] border-[var(--ink)] ring-2 ring-[var(--accent)]/40"
                    : "z-10 bg-[var(--surface)]/95 border-[var(--border)] hover:scale-105"
                }`}
              >
                <div className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: r.color }} />
                  <span className="text-[10px] font-mono-num font-semibold text-[var(--ink-faint)]">{r.code}</span>
                </div>
                <div className="text-xs font-semibold text-[var(--ink)] whitespace-nowrap">{r.word}</div>
              </button>
            );
          })}
        </div>

        {/* Visual Without-Skill vs With-Skill Callout */}
        <div className="lg:col-span-4 flex flex-col justify-between gap-3">
          <div className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3.5 space-y-1">
            <div className="text-[10px] font-mono-num uppercase text-[var(--fail)] font-semibold">Without Skill</div>
            <div className="text-sm font-medium text-[var(--ink-muted)]">{item.noSkill}</div>
          </div>

          <div
            className="rounded-xl border bg-[var(--surface)] p-4 space-y-1.5 flex-1 flex flex-col justify-center"
            style={{ borderColor: focused.color }}
          >
            <div className="text-[10px] font-mono-num uppercase font-semibold" style={{ color: focused.color }}>
              With Skill · {focused.name}
            </div>
            <div className="font-display text-2xl font-medium text-[var(--ink)]">{focused.word}</div>
            <div className="text-xs text-[var(--ink-muted)] italic">“{focused.example}”</div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ---------- 3. Interactive Visual Bass Fretboard & Playable Synth Preview (bass-practice) ---------- */
const BASS_NOTES = [
  { step: 0, stringIdx: 3, fret: 0, note: "E1", hz: 41.2, finger: "0" },
  { step: 2, stringIdx: 3, fret: 3, note: "G1", hz: 49.0, finger: "2" },
  { step: 4, stringIdx: 2, fret: 0, note: "A1", hz: 55.0, finger: "0" },
  { step: 6, stringIdx: 2, fret: 2, note: "B1", hz: 61.74, finger: "1" },
  { step: 8, stringIdx: 1, fret: 0, note: "D2", hz: 73.42, finger: "0" },
  { step: 10, stringIdx: 1, fret: 2, note: "E2", hz: 82.41, finger: "2" },
  { step: 12, stringIdx: 2, fret: 2, note: "B1", hz: 61.74, finger: "1" },
  { step: 14, stringIdx: 3, fret: 3, note: "G1", hz: 49.0, finger: "2" },
];

function BassFretboardVisual() {
  const [bpm, setBpm] = useState(85);
  const [playing, setPlaying] = useState(false);
  const [activeStep, setActiveStep] = useState<number | null>(null);
  const timerRef = useRef<number | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);

  const playNote = (hz: number) => {
    const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!Ctx) return;
    if (!audioCtxRef.current) audioCtxRef.current = new Ctx();
    const ctx = audioCtxRef.current;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(hz * 2, ctx.currentTime); // Audible fundamental + 1st harmonic on laptop speakers
    gain.gain.setValueAtTime(0.28, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.24);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.26);
  };

  const togglePlay = () => {
    if (playing) {
      if (timerRef.current) window.clearInterval(timerRef.current);
      setPlaying(false);
      setActiveStep(null);
      return;
    }
    setPlaying(true);
    let idx = 0;
    const stepMs = (60 / bpm / 4) * 1000;
    const tick = () => {
      const s = idx % 16;
      setActiveStep(s);
      const hit = BASS_NOTES.find((n) => n.step === s);
      if (hit) playNote(hit.hz);
      idx++;
    };
    tick();
    timerRef.current = window.setInterval(tick, stepMs);
  };

  const strings = ["G2", "D2", "A1", "E1"];
  const frets = [0, 1, 2, 3, 4, 5];
  const activeNote = BASS_NOTES.find((n) => n.step === activeStep);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
          <Volume2 className="w-4 h-4 text-[var(--accent)]" />
          <span>Interactive Fretboard &amp; Tempo Ladder (E Minor Pocket)</span>
        </div>
        <div className="flex items-center gap-2">
          {[70, 85, 100].map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => {
                setBpm(t);
                if (playing && timerRef.current) {
                  window.clearInterval(timerRef.current);
                  setPlaying(false);
                  setActiveStep(null);
                }
              }}
              className={`px-2 py-1 rounded text-[11px] font-mono-num border cursor-pointer ${
                bpm === t ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]" : "border-[var(--border)] text-[var(--ink-muted)]"
              }`}
            >
              {t} BPM
            </button>
          ))}
          <button
            type="button"
            onClick={togglePlay}
            className="min-h-[32px] px-3 rounded-lg bg-emerald-600 text-white text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer"
          >
            {playing ? <Square className="w-3 h-3" /> : <Play className="w-3 h-3" />}
            {playing ? "Stop" : "Hear Groove"}
          </button>
        </div>
      </div>

      {/* Warm Roasted Maple & Brass Visual 4-String Bass Neck (Zero Black!) */}
      <div
        className="rounded-2xl border border-[#d6c2a1] p-4 overflow-x-auto shadow-inner"
        style={{ background: "linear-gradient(135deg, #f6ebd8 0%, #e9d4b2 55%, #dfc297 100%)" }}
      >
        <svg viewBox="0 0 640 160" className="w-full min-w-[460px] h-auto">
          {/* Warm Ivory Fretboard Binding & Nut */}
          <rect x="64" y="18" width="556" height="112" rx="6" fill="#d9bc91" fillOpacity="0.45" stroke="#c3a476" strokeWidth="1.5" />
          <rect x="64" y="18" width="7" height="112" fill="#fffdf7" stroke="#c7b299" strokeWidth="1" rx="2" />
          {/* Pearl Inlay Dots on Frets 3 & 5 */}
          <circle cx={64 + 3 * 96 - 48} cy="74" r="5" fill="#fffdf7" opacity="0.85" />
          <circle cx={64 + 5 * 96 - 48} cy="74" r="5" fill="#fffdf7" opacity="0.85" />
          {frets.slice(1).map((f) => (
            <g key={f}>
              <line x1={64 + f * 96} y1="18" x2={64 + f * 96} y2="130" stroke="#9e8057" strokeWidth="2.2" />
              <text x={64 + f * 96 - 48} y="149" textAnchor="middle" fill="#6b5335" fontSize="11" fontFamily="monospace" fontWeight="600">
                Fret {f}
              </text>
            </g>
          ))}
          <text x="42" y="149" textAnchor="middle" fill="#6b5335" fontSize="11" fontFamily="monospace" fontWeight="600">Open</text>

          {/* 4 Bronze Strings G-D-A-E */}
          {strings.map((label, sIdx) => {
            const y = 32 + sIdx * 28;
            return (
              <g key={label}>
                <text x="16" y={y + 4} fill="#574128" fontSize="12" fontFamily="monospace" fontWeight="700">
                  {label}
                </text>
                <line x1="42" y1={y} x2="620" y2={y} stroke="#785a3d" strokeWidth={1.6 + sIdx * 0.7} />
              </g>
            );
          })}

          {/* Verified Pitch Dots */}
          {BASS_NOTES.map((n, i) => {
            const cx = n.fret === 0 ? 48 : 64 + n.fret * 96 - 48;
            const cy = 32 + n.stringIdx * 28;
            const lit = activeNote?.note === n.note && activeNote?.fret === n.fret;
            return (
              <g key={`${n.note}-${i}`} className="cursor-pointer" onClick={() => playNote(n.hz)}>
                <circle
                  cx={cx}
                  cy={cy}
                  r={lit ? 14 : 11.5}
                  fill={lit ? "#047857" : "#c2410c"}
                  stroke="#fffdf7"
                  strokeWidth={lit ? 2.8 : 1.8}
                />
                <text x={cx} y={cy + 4} textAnchor="middle" fill="#ffffff" fontSize="10" fontFamily="monospace" fontWeight="700">
                  {n.note}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Visual Guard Comparison */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs font-mono-num">
        <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 flex items-center justify-between">
          <span className="text-[var(--fail)]">No-Skill Tab Hallucination: E|0-2-5-7|</span>
          <span className="text-[var(--ink-faint)]">F#1 ≠ G1 ❌</span>
        </div>
        <div className="rounded-lg border border-emerald-500/40 bg-[var(--bg)] p-3 flex items-center justify-between">
          <span className="text-[var(--pass)]">Verified Tab: E|0-3| A|0-2| D|0-2|</span>
          <span className="text-[var(--pass)]">0 mismatches ✅</span>
        </div>
      </div>
    </div>
  );
}

/* ---------- 4. Recharts Capability Radar (chamuyo Main Flow) ---------- */
function MainFlowRadarVisual({ snapshot }: { snapshot: Snapshot }) {
  const data = snapshot.capacities.map((c) => ({
    axis: c.id,
    "Without Skill": c.no_skill,
    Past: c.past,
    Present: c.present,
  }));

  return (
    <div className="space-y-2">
      <div className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
        Capability Envelope: Without Skill vs. Past vs. Present
      </div>
      <div className="h-[260px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <RadarChart data={data}>
            <PolarGrid stroke="var(--border)" />
            <PolarAngleAxis dataKey="axis" tick={{ fontSize: 11, fill: "var(--ink-muted)" }} />
            <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10, fill: "var(--ink-faint)" }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "var(--surface)",
                borderColor: "var(--border)",
                borderRadius: "8px",
                fontSize: "12px",
              }}
            />
            <Legend wrapperStyle={{ fontSize: "12px" }} />
            <Radar name="Without Skill" dataKey="Without Skill" stroke="#9ca3af" fill="#9ca3af" fillOpacity={0.18} />
            <Radar name="Past" dataKey="Past" stroke="#d97706" fill="#d97706" fillOpacity={0.15} />
            <Radar name="Present" dataKey="Present" stroke="#059669" fill="#059669" fillOpacity={0.28} strokeWidth={2} />
          </RadarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

function ComicEvolutionShowcase() {
  const [specimen, setSpecimen] = useState<"marquetry" | "signpainter">("marquetry");
  const isMarq = specimen === "marquetry";
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
          Art-IS-Story Evolution · Gen 0 Generic vs. Gen 2 Experimental
        </div>
        <div className="inline-flex rounded-lg border border-[var(--border)] bg-[var(--bg)] p-0.5 text-[11px] font-mono-num">
          <button
            type="button"
            onClick={() => setSpecimen("marquetry")}
            className={`px-2.5 py-1 rounded-md cursor-pointer transition ${
              isMarq ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"
            }`}
          >
            #150 Wood Marquetry Cutaway
          </button>
          <button
            type="button"
            onClick={() => setSpecimen("signpainter")}
            className={`px-2.5 py-1 rounded-md cursor-pointer transition ${
              !isMarq ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"
            }`}
          >
            #77 Sign-Painter Comedy
          </button>
        </div>
      </div>
      <ImageCompareWipe
        title={
          isMarq
            ? "Same Premise: Gen 0 Generic 4-Box Grid → Gen 2 #150 Wood Veneer Cutaway"
            : "Tonal Range: Gen 0 Generic 4-Box Grid → Gen 2 #77 West African Enamel Poster"
        }
        beforeSrc="/specimens/comic-gen0-before.jpg"
        noSkillSrc="/deslopify/comic-noskill.jpg"
        afterSrc={isMarq ? "/specimens/comic-gen2-marquetry.jpg" : "/specimens/comic-gen2-signpainter.jpg"}
      />
    </div>
  );
}

interface SparkCard {
  id: number;
  collision: string;
  env: string;
  style: string;
  genre: string;
  resolution: string;
  hook: string;
  color: string;
  tint: string;
}

const SAMPLE_SPARKS: SparkCard[] = [
  {
    id: 1,
    collision: "Municipal Pigeon Census × 1984 River-Ferry Customs",
    env: "Foggy Rosario port shed smelling of diesel and wet stamp ink",
    style: "Deadpan Inspection Log",
    genre: "Kinetic Farce",
    resolution: "Inverted Punchline",
    hook: "Form 14-B requires every bird crossing midnight customs to declare contraband bread.",
    color: "#9333ea",
    tint: "#faf5ff",
  },
  {
    id: 2,
    collision: "Thermal Receipt Audit × Flooded Subway Night Market",
    env: "Knee-deep warm rainwater reflecting neon dumpling lanterns",
    style: "Found-Artifact Epistolary",
    genre: "Weird Realism",
    resolution: "Unresolved Eerie Echo",
    hook: "Line item #47 on the soaked receipt charges $0.00 for 'one returned childhood Tuesday.'",
    color: "#c2410c",
    tint: "#fff7ed",
  },
  {
    id: 3,
    collision: "Retired Scooter Mechanic × Monsoon Kite Duel",
    env: "Steep Valparaíso corrugated-tin rooftops above slamming surf",
    style: "Oral Folk-Fable Cadence",
    genre: "Mythic Road Comedy",
    resolution: "Bittersweet Trade",
    hook: "Whoever cuts the lightning-kite's glass string wins the hill—and loses one name they love.",
    color: "#047857",
    tint: "#ecfdf5",
  },
  {
    id: 4,
    collision: "Dentist Waiting Room × Stolen Orchestra Timpani",
    env: "Sun-bleached 1970s lobby with buzzing aquarium and velvet kettle drums",
    style: "Screwball Patter Comedy",
    genre: "Bottle Heist",
    resolution: "Escalating Chain-Reaction",
    hook: "Nobody asks why two tuxedos are rolling a copper timpani past the magazines at 2:10 PM.",
    color: "#0369a1",
    tint: "#f0f9ff",
  },
  {
    id: 5,
    collision: "Salt-Flat Weather Balloon × 3 AM Coin Laundromat",
    env: "Hum of 12 brass dryers under flickering sodium strip lights",
    style: "Hardboiled Micro-Voice",
    genre: "Intimate Urban Mystery",
    resolution: "Quiet Axis Shift",
    hook: "Dryer #6 always spits out one mismatched wool sock that predicts tomorrow's exact storm.",
    color: "#b45309",
    tint: "#fffbeb",
  },
];

function StorySparksColliderVisual() {
  const [pickedStyle, setPickedStyle] = useState(0);
  const [pickedEnv, setPickedEnv] = useState(2);
  const [pickedRes, setPickedRes] = useState(3);

  const styleCard = SAMPLE_SPARKS[pickedStyle];
  const envCard = SAMPLE_SPARKS[pickedEnv];
  const resCard = SAMPLE_SPARKS[pickedRes];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
          5-Axis THIS + THAT Collision Deck · Interactive Pick & Splice Feeder
        </div>
        <span className="font-mono-num text-[11px] px-2.5 py-1 rounded-full bg-[#fef2f2] text-[#b91c1c] border border-[#fecaca]">
          No-Skill AI Trap: "Secret library / clockmaker stops time"
        </span>
      </div>

      {/* 5 Orthogonal Sparks */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-2.5">
        {SAMPLE_SPARKS.map((sp, idx) => (
          <div
            key={sp.id}
            className="rounded-xl border border-[var(--border)] bg-[var(--bg)] p-3 flex flex-col justify-between space-y-2.5"
            style={{ borderTopWidth: "3px", borderTopColor: sp.color }}
          >
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-1">
                <span className="font-mono-num text-[11px] font-bold" style={{ color: sp.color }}>
                  #{sp.id}
                </span>
                <span
                  className="font-mono-num text-[9.5px] px-1.5 py-0.5 rounded-full truncate"
                  style={{ backgroundColor: sp.tint, color: sp.color }}
                >
                  {sp.genre}
                </span>
              </div>
              <div className="text-xs font-semibold text-[var(--ink)] leading-snug">{sp.collision}</div>
              <div className="text-[11px] text-[var(--ink-muted)] leading-snug">{sp.hook}</div>
            </div>
            <div className="pt-2 border-t border-[var(--border)]/60 space-y-1">
              <div className="text-[10px] font-mono-num text-[var(--ink-faint)] truncate">{sp.style}</div>
              <div className="text-[10px] font-mono-num text-[var(--ink-faint)] truncate">→ {sp.resolution}</div>
              <div className="flex flex-wrap gap-1 pt-1">
                <button
                  type="button"
                  onClick={() => setPickedStyle(idx)}
                  className={`px-1.5 py-0.5 rounded text-[9.5px] font-mono-num cursor-pointer border transition ${
                    pickedStyle === idx ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]" : "border-[var(--border)] text-[var(--ink-muted)]"
                  }`}
                >
                  Style
                </button>
                <button
                  type="button"
                  onClick={() => setPickedEnv(idx)}
                  className={`px-1.5 py-0.5 rounded text-[9.5px] font-mono-num cursor-pointer border transition ${
                    pickedEnv === idx ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]" : "border-[var(--border)] text-[var(--ink-muted)]"
                  }`}
                >
                  Env
                </button>
                <button
                  type="button"
                  onClick={() => setPickedRes(idx)}
                  className={`px-1.5 py-0.5 rounded text-[9.5px] font-mono-num cursor-pointer border transition ${
                    pickedRes === idx ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]" : "border-[var(--border)] text-[var(--ink-muted)]"
                  }`}
                >
                  Ending
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Live Spliced Ideation Handoff Vector */}
      <div className="rounded-xl border border-[var(--border)] bg-[#faf5ff] p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1 min-w-0">
          <div className="font-mono-num text-[10.5px] uppercase tracking-[0.08em] text-[#7e22ce] font-semibold">
            Live Spliced Ideation Handoff (Ready for Prose or comic-pages)
          </div>
          <div className="text-xs text-[#1c1917]">
            <strong>Style #{styleCard.id}:</strong> {styleCard.style} · <strong>Environment #{envCard.id}:</strong> {envCard.env} · <strong>Resolution #{resCard.id}:</strong> {resCard.resolution}
          </div>
        </div>
        <span className="font-mono-num text-[11px] px-3 py-1 rounded-full bg-white border border-[#d8b4fe] text-[#7e22ce] shrink-0">
          5/5 orthogonal axes
        </span>
      </div>
    </div>
  );
}

export function VisualOutputLab({ skillName, snapshot }: Props) {
  if (skillName === "deslopify") {
    return (
      <ImageCompareWipe
        title="Visual Output Comparison · Club Flyer Deslopify"
        beforeSrc="/deslopify/poster-before.jpg"
        noSkillSrc="/deslopify/poster-noskill.jpg"
        afterSrc="/deslopify/poster-after.jpg"
      />
    );
  }
  if (skillName === "comic-pages") {
    return <ComicEvolutionShowcase />;
  }
  if (skillName === "regional-es-en") {
    return <RegionalExecutionVisual />;
  }
  if (skillName === "bass-practice") {
    return <BassFretboardVisual />;
  }
  if (skillName === "story-sparks") {
    return <StorySparksColliderVisual />;
  }
  return <MainFlowRadarVisual snapshot={snapshot} />;
}
