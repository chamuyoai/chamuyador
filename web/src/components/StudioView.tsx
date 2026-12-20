import { useMemo, useState } from "react";
import { ArrowRight, CloudDownload, LayoutGrid, Network, Plug, Wrench } from "lucide-react";
import { getCurrentAccessToken } from "../lib/amplifyDb";
import { extractDriveFileId, fetchDriveSkillFile, getSavedGoogleClientId, requestDriveAccessToken } from "../lib/googleDrive";
import { type Lang } from "../lib/i18n";
import type { RuntimeCapabilities } from "../lib/runtimeProbe";
import type { Snapshot } from "../lib/types";
import { SkillEcosystemCanvas } from "./SkillEcosystemCanvas";

interface Props {
  snapshot: Snapshot;
  lang: Lang;
  runtime: RuntimeCapabilities;
  onSelectSkill: (name: string) => void;
  onOpenLab: () => void;
  onOpenShowcase: () => void;
}

const SUBSKILL_AIMS: Record<string, { aim: string; tagline: string; liftLabel: string }> = {
  chamuyo: {
    aim: "main-flow",
    tagline: "Fast-thinker router, quiet posture, zero unprompted interruptions",
    liftLabel: "Root orchestrator",
  },
  deslopify: {
    aim: "faithful-craft",
    tagline: "Stay close to the original work; surgically remove AI-slop aesthetics",
    liftLabel: "Fidelity + anti-slop",
  },
  "comic-pages": {
    aim: "creative-imagination",
    tagline: "Bold human cartoonist imagination on the user's faithful story spine",
    liftLabel: "Parallel art waves",
  },
  "bass-practice": {
    aim: "human-practice",
    tagline: "Visual fretboard graphic, verified E-A-D-G tab, and Lyria play-along track",
    liftLabel: "Fret-to-pitch verified",
  },
  "regional-es-en": {
    aim: "accuracy-and-divergence",
    tagline: "Non-1-to-1 Spanish ↔ English surfacing regional vegetables, plants & idioms",
    liftLabel: "AR / CA / MX / CO / ES",
  },
  "story-sparks": {
    aim: "divergent-ideation",
    tagline: "5 radically distinct THIS + THAT prompts (style, genre, setting, resolution) with pick-or-splice handoff",
    liftLabel: "5-axis collision deck",
  },
};

const MISSING_CAPABILITY_HIGHLIGHTS = [
  {
    id: "cap-watermarks",
    skill: "deslopify",
    title: "Remove watermarks & pixel-level inpainting",
    detail: "Needs a non-AI pixel/inpaint step (Chunche or Stability inpaint) rather than regenerating the whole image.",
  },
  {
    id: "cap-lyria-audio",
    skill: "bass-practice",
    title: "Direct Lyria audio preview playback inside runs",
    detail: "Currently outputs ready-to-run Lyria prompts; hooking live audio stems lets you A/B groove feel by ear.",
  },
  {
    id: "cap-bedrock-access",
    skill: "chamuyo",
    title: "Unlock 1 live Bedrock judge model on this AWS account",
    detail: "Unblocks live swapped A/B & opinion-driven evolution (Ergo allowlist, Anthropic use-case form, or Nova TPM quota).",
  },
];

export function StudioView({ snapshot, runtime, onSelectSkill }: Props) {
  const [viewMode, setViewMode] = useState<"graph" | "cards">("graph");
  const [showPlugin, setShowPlugin] = useState(false);
  const [extDriveRef, setExtDriveRef] = useState("");
  const [extName, setExtName] = useState("");
  const [extMd, setExtMd] = useState("");
  const [extOpinion, setExtOpinion] = useState<{ fix: string; research: string; taste: string; words: number; hasOpinion: boolean } | null>(null);
  const [extBusy, setExtBusy] = useState(false);
  const [extStatus, setExtStatus] = useState<string | null>(null);
  const [ergoEvolution, setErgoEvolution] = useState<string | null>(null);

  const v3Scores = useMemo(() => {
    const p = snapshot.validation_lab.profiles.find((x) => x.id === "v3-gqm-calibrated");
    const map: Record<string, number> = {};
    p?.scores.forEach((s) => (map[s.skill] = s.score));
    return map;
  }, [snapshot]);

  const avgDelta = useMemo(() => {
    const caps = snapshot.capacities || [];
    if (!caps.length) return 32;
    const ns = caps.reduce((a, c) => a + c.no_skill, 0) / caps.length;
    const pr = caps.reduce((a, c) => a + c.present, 0) / caps.length;
    return Math.round(pr - ns);
  }, [snapshot]);

  const cards = useMemo(() => {
    const runMap = new Map(snapshot.strands_runs.map((r) => [r.skill, r]));
    const list = [
      {
        name: "chamuyo",
        isRoot: true,
        version: snapshot.catalog.core.version,
        score: 89,
        noSkill: Math.max(40, 89 - avgDelta),
        runs: runMap.get("chamuyo")?.candidates_evaluated ?? 0,
        ...(SUBSKILL_AIMS.chamuyo),
      },
      ...snapshot.catalog.skills.map((s) => {
        const sc = Math.round(v3Scores[s.name] ?? 86);
        const meta = SUBSKILL_AIMS[s.name] ?? {
          aim: s.category,
          tagline: s.description,
          liftLabel: `v${s.version}`,
        };
        return {
          name: s.name,
          isRoot: false,
          version: s.version,
          score: sc,
          noSkill: Math.max(38, sc - avgDelta),
          runs: runMap.get(s.name)?.candidates_evaluated ?? 0,
          ...meta,
        };
      }),
    ];
    return list;
  }, [snapshot, v3Scores, avgDelta]);

  const inspectPluggedSkill = (rawText = extMd) => {
    const grab = (label: string) => {
      const m = rawText.match(new RegExp(`-\\s*\\*\\*${label}\\*\\*:\\s*(.+)`, "i"));
      return m ? m[1].trim() : "";
    };
    const fix = grab("Fix up front");
    const research = grab("Research");
    const taste = grab("Taste");
    const words = rawText.trim() ? rawText.trim().split(/\s+/).length : 0;
    setExtOpinion({ fix, research, taste, words, hasOpinion: Boolean(fix || taste) });
  };

  const loadFromDrive = async () => {
    const fileId = extractDriveFileId(extDriveRef);
    if (!fileId) {
      setExtStatus("Paste a valid Google Drive file URL or file ID.");
      return;
    }
    const clientId = getSavedGoogleClientId();
    if (!clientId) {
      setExtStatus("Set your Google Drive Client ID once in Vault, or paste markdown below.");
      return;
    }
    setExtBusy(true);
    setExtStatus("Loading standalone skill from Drive…");
    try {
      const token = await requestDriveAccessToken(clientId);
      const file = await fetchDriveSkillFile(token, fileId);
      setExtName(file.name.replace(/\.(md|txt|json)$/i, ""));
      setExtMd(file.content);
      inspectPluggedSkill(file.content);
      setExtStatus(`Loaded '${file.name}' (${file.content.split(/\s+/).length} words).`);
    } catch (err) {
      setExtStatus(err instanceof Error ? err.message : "Could not read Drive file.");
    } finally {
      setExtBusy(false);
    }
  };

  const evolveWithErgo = async () => {
    if (extMd.trim().length < 20) {
      setExtStatus("Paste or load a skill first.");
      return;
    }
    inspectPluggedSkill(extMd);
    setExtBusy(true);
    setExtStatus("Running opinion-driven evolution on Bedrock…");
    setErgoEvolution(null);
    try {
      const jwt = await getCurrentAccessToken();
      if (!jwt) {
        setExtStatus("Local opinion extracted. Sign in under Vault to run live Bedrock evolution.");
        return;
      }
      const resp = await fetch("/api/skills/analyze-external", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${jwt}` },
        body: JSON.stringify({ name: extName || "drive-standalone-skill", skill_md: extMd }),
      });
      const data = (await resp.json()) as { ok?: boolean; analysis?: string; error?: string };
      if (!resp.ok || !data.ok) {
        setExtStatus(data.error || `HTTP ${resp.status}`);
        return;
      }
      setErgoEvolution(data.analysis || "");
      setExtStatus("Suggestions & evolved delta card ready.");
    } catch (err) {
      setExtStatus(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setExtBusy(false);
    }
  };

  return (
    <div className="space-y-8 motion-fade">
      {/* Minimal Top Bar: Graph Canvas First */}
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <div className="text-[11px] font-mono-num uppercase tracking-[0.12em] text-[var(--ink-faint)]">
            {runtime.label} · v{snapshot.version}
          </div>
          <h1 className="font-display text-3xl font-medium text-[var(--ink)] mt-0.5">Skill Ecosystem Graph</h1>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
          <div className="inline-flex rounded-lg border border-[var(--border)] bg-[var(--surface)] p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setViewMode("graph")}
              className={`px-3 py-1.5 rounded-md font-medium inline-flex items-center gap-1.5 cursor-pointer ${
                viewMode === "graph" ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"
              }`}
            >
              <Network className="w-3.5 h-3.5" /> Graph
            </button>
            <button
              type="button"
              onClick={() => setViewMode("cards")}
              className={`px-3 py-1.5 rounded-md font-medium inline-flex items-center gap-1.5 cursor-pointer ${
                viewMode === "cards" ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"
              }`}
            >
              <LayoutGrid className="w-3.5 h-3.5" /> Cards
            </button>
          </div>
          <button
            type="button"
            onClick={() => setShowPlugin((v) => !v)}
            className="min-h-[34px] px-3 rounded-lg border border-[var(--border)] hover:border-[var(--ink)] text-xs font-medium text-[var(--ink)] inline-flex items-center gap-1.5 cursor-pointer"
          >
            <Plug className="w-3.5 h-3.5" /> Plug In Drive Skill
          </button>
        </div>
      </header>

      {/* Collapsible Standalone Drive Skill Plugin */}
      {showPlugin && (
        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-3">
          <div className="space-y-0.5">
            <h2 className="text-sm font-semibold text-[var(--ink)]">Plug In Any Standalone Skill (Google Drive or Paste)</h2>
            <p className="text-xs text-[var(--ink-muted)]">
              Suggest and evolve any standalone skill from Drive without Chamuyo's skill → subskill structure.
            </p>
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              value={extDriveRef}
              onChange={(e) => setExtDriveRef(e.target.value)}
              placeholder="Google Drive file URL or ID (optional)"
              className="flex-1 min-h-[36px] px-3 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs font-mono-num"
            />
            <button
              type="button"
              disabled={extBusy}
              onClick={() => void loadFromDrive()}
              className="min-h-[36px] px-3.5 rounded-lg border border-[var(--border)] hover:border-[var(--ink)] text-xs font-medium text-[var(--ink)] inline-flex items-center justify-center gap-1.5 cursor-pointer shrink-0 disabled:opacity-50"
            >
              <CloudDownload className="w-3.5 h-3.5" /> Load from Drive
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input
              type="text"
              value={extName}
              onChange={(e) => setExtName(e.target.value)}
              placeholder="Skill name"
              className="min-h-[36px] px-3 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs font-mono-num"
            />
            <button
              type="button"
              disabled={extBusy}
              onClick={() => inspectPluggedSkill()}
              className="min-h-[36px] px-3 rounded-lg border border-[var(--border)] hover:border-[var(--ink)] text-xs font-medium text-[var(--ink)] cursor-pointer disabled:opacity-50"
            >
              Inspect Opinion
            </button>
            <button
              type="button"
              disabled={extBusy}
              onClick={() => void evolveWithErgo()}
              className="min-h-[36px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-xs font-medium cursor-pointer disabled:opacity-50"
            >
              Suggest &amp; Evolve
            </button>
          </div>
          <textarea
            rows={4}
            value={extMd}
            onChange={(e) => setExtMd(e.target.value)}
            placeholder="Paste any standalone SKILL.md here…"
            className="w-full p-3 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs font-mono-num"
          />
          {extStatus && <div className="text-xs font-mono-num text-[var(--ink-muted)]">{extStatus}</div>}
          {extOpinion && (
            <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 text-xs space-y-1">
              <div className="font-mono-num text-[11px] font-semibold text-[var(--pass)]">
                {extOpinion.hasOpinion ? "Opinion Detected" : "No Explicit Opinion Yet"} · {extOpinion.words}w
              </div>
              {extOpinion.fix && <div><strong>Fix up front:</strong> {extOpinion.fix}</div>}
              {extOpinion.taste && <div><strong>Taste:</strong> {extOpinion.taste}</div>}
            </div>
          )}
          {ergoEvolution && (
            <pre className="p-3.5 rounded-lg border border-[var(--accent)]/40 bg-[var(--bg)] text-xs font-mono-num whitespace-pre-wrap">
              {ergoEvolution}
            </pre>
          )}
        </section>
      )}

      {/* Primary Spatial Graph Canvas (or Visual Cards Grid toggle) */}
      {viewMode === "graph" ? (
        <SkillEcosystemCanvas snapshot={snapshot} onSelectSkill={onSelectSkill} />
      ) : (
        <>
          <section className="space-y-2.5">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.08em] text-[var(--ink-muted)]">
              <Wrench className="w-3.5 h-3.5 text-[var(--accent)]" />
              <span>Can't Do Yet</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {MISSING_CAPABILITY_HIGHLIGHTS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectSkill(item.skill)}
                  className="text-left border border-dashed border-amber-500/60 hover:border-amber-500 rounded-xl bg-[var(--surface)] p-4 space-y-1 transition cursor-pointer"
                >
                  <div className="text-[10px] font-mono-num uppercase text-amber-600">{item.skill}</div>
                  <div className="text-sm font-medium text-[var(--ink)]">{item.title}</div>
                </button>
              ))}
            </div>
          </section>

          <section className="space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {cards.map((c) => {
            const lift = c.score - c.noSkill;
            const thumb =
              c.name === "deslopify"
                ? "/deslopify/poster-after.jpg"
                : c.name === "comic-pages"
                  ? "/deslopify/comic-after.jpg"
                  : null;
            return (
              <button
                key={c.name}
                type="button"
                onClick={() => onSelectSkill(c.name)}
                className="text-left border border-[var(--border)] hover:border-[var(--ink)] rounded-xl bg-[var(--surface)] overflow-hidden flex flex-col justify-between transition cursor-pointer group"
              >
                {/* Visual Strip on Every Subskill Card (zero walls of text!) */}
                {thumb ? (
                  <div className="h-32 w-full bg-[#efe8dc] relative overflow-hidden border-b border-[var(--border)]">
                    <img
                      src={thumb}
                      alt={c.name}
                      className="w-full h-full object-cover object-center group-hover:scale-105 transition duration-300"
                    />
                    <span className="absolute bottom-2 right-2 px-2.5 py-0.5 rounded-full bg-white/90 text-[#1c1917] shadow-xs text-[10px] font-mono-num font-semibold">
                      Interactive Wipe →
                    </span>
                  </div>
                ) : c.name === "regional-es-en" ? (
                  <div className="h-24 w-full bg-[var(--bg)] border-b border-[var(--border)] px-4 flex items-center justify-between gap-2 overflow-hidden">
                    <div className="flex flex-wrap gap-1.5">
                      {[
                        { r: "AR", w: "palta · zapallo", col: "#6366f1" },
                        { r: "CA", w: "aguacate · ayote", col: "#d97706" },
                        { r: "MX", w: "elote · ejotes", col: "#059669" },
                        { r: "CO", w: "ahuyama", col: "#0ea5e9" },
                      ].map((chip) => (
                        <span
                          key={chip.r}
                          className="text-[11px] font-mono-num px-2 py-0.5 rounded-full bg-[var(--surface)] border border-[var(--border)] inline-flex items-center gap-1"
                        >
                          <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: chip.col }} />
                          <strong>{chip.r}</strong> {chip.w}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : c.name === "bass-practice" ? (
                  <div
                    className="h-24 w-full border-b border-[var(--border)] px-4 flex items-center justify-center"
                    style={{ background: "linear-gradient(90deg, #f3e5cc 0%, #e7cfa8 100%)" }}
                  >
                    <svg viewBox="0 0 320 64" className="w-full h-14">
                      {[12, 24, 36, 48].map((y, idx) => (
                        <line key={y} x1="12" y1={y} x2="308" y2={y} stroke="#785a3d" strokeWidth={1 + idx * 0.4} />
                      ))}
                      {[60, 120, 180, 240].map((x) => (
                        <line key={x} x1={x} y1="8" x2={x} y2="54" stroke="#a68a64" strokeWidth="1.5" />
                      ))}
                      <circle cx="30" cy="48" r="6" fill="#047857" stroke="#fff" strokeWidth="1.5" />
                      <circle cx="150" cy="48" r="6" fill="#c2410c" stroke="#fff" strokeWidth="1.5" />
                      <circle cx="90" cy="36" r="6" fill="#b45309" stroke="#fff" strokeWidth="1.5" />
                      <circle cx="210" cy="24" r="6" fill="#047857" stroke="#fff" strokeWidth="1.5" />
                    </svg>
                  </div>
                ) : c.name === "story-sparks" ? (
                  <div
                    className="h-24 w-full border-b border-[var(--border)] px-4 flex items-center gap-1.5 flex-wrap overflow-hidden"
                    style={{ background: "linear-gradient(135deg, #faf5ff 0%, #fff7ed 100%)" }}
                  >
                    {[
                      { n: "#1", w: "Pigeon Census × Cold-War Ferry", col: "#9333ea" },
                      { n: "#2", w: "Receipts × Flooded Subway", col: "#c2410c" },
                      { n: "#3", w: "Scooter Shop × Monsoon Kites", col: "#047857" },
                      { n: "#4", w: "Dentist × Stolen Timpani", col: "#0369a1" },
                    ].map((chip) => (
                      <span
                        key={chip.n}
                        className="text-[11px] font-mono-num px-2 py-0.5 rounded-full bg-[var(--surface)] border border-[var(--border)] inline-flex items-center gap-1"
                      >
                        <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: chip.col }} />
                        <strong>{chip.n}</strong> {chip.w}
                      </span>
                    ))}
                  </div>
                ) : null}

                <div className="p-4 sm:p-5 flex-1 flex flex-col justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <h2 className="font-display text-xl font-medium text-[var(--ink)]">{c.name}</h2>
                        <span className="text-[10px] font-mono-num px-2 py-0.5 rounded bg-[var(--bg)] border border-[var(--border)] text-[var(--ink-muted)]">
                          {c.aim}
                        </span>
                      </div>
                      <span className="text-[11px] font-mono-num text-[var(--ink-faint)]">v{c.version}</span>
                    </div>
                    <p className="text-xs text-[var(--ink-muted)] line-clamp-1">{c.tagline}</p>
                  </div>

                  <div className="pt-2.5 border-t paper-rule flex items-center justify-between text-xs font-mono-num">
                    <div className="flex items-center gap-2">
                      <span className="text-[var(--ink)] font-semibold">{c.score}/100</span>
                      <span className="text-[var(--pass)]">+{lift}</span>
                    </div>
                    <span className="font-sans text-xs font-medium text-[var(--ink)] group-hover:text-[var(--accent)] inline-flex items-center gap-1">
                      Explore <ArrowRight className="w-3.5 h-3.5" />
                    </span>
                  </div>
                </div>
              </button>
            );
          })}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
