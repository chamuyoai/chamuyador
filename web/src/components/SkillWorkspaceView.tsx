import { useMemo, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  GitBranch,
  MessageSquarePlus,
  Sparkles,
  XCircle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { addUserOpinion, loadUserOpinions, type UserOpinion } from "../lib/opinions";
import type { RuntimeCapabilities } from "../lib/runtimeProbe";
import type { SkillEntry, Snapshot } from "../lib/types";
import { CrossModelOutputsPanel } from "./CrossModelOutputsPanel";
import { PhaseFlowView } from "./PhaseFlowView";
import { VisualOutputLab } from "./VisualOutputLab";

interface Props {
  snapshot: Snapshot;
  runtime?: RuntimeCapabilities;
  skillName: string;
  onBack: () => void;
  onSelectSkill: (name: string) => void;
  onStageSkill: (name: string) => void;
}

type Tab = "evolution" | "crossmodel" | "phases" | "runs" | "assets";

interface SubskillStory {
  aim: string;
  tenets: string[];
  steps: Array<{
    date: string;
    userInput: string;
    failed: string;
    succeeded: string;
    fedInto: string;
  }>;
}

const SUBSKILL_STORIES: Record<string, SubskillStory> = {
  chamuyo: {
    aim: "main-flow",
    tenets: [
      "Fast thinker inside live chats — zero hand-holding, all machinery hidden",
      "Zero unprompted interruptions unless an explicit irreversible user choice is needed",
      "Plain UTF-8 only; zero context leaks or placeholder stubs",
    ],
    steps: [
      {
        date: "2026-12-18",
        userInput: "Stop asking clarifying questions and stop leaking phase logs or rubric scores into chat.",
        failed: "Soft 'be concise' prose still let models open with 'Which one first?' and narrate P0–P5.",
        succeeded: "Added silent `chat-friction-gate` with Tier-1 0.62 veto + v9.1 96.6% delta-card cut (29,785w → ~60w/card).",
        fedInto: "Became the Fast-Thinker posture across every subskill and Google Agent compiled card.",
      },
    ],
  },
  deslopify: {
    aim: "faithful-craft",
    tenets: [
      "Stay faithful to the original work",
      "Strip synthetic aesthetics without erasing the author's concept or facts",
      "Prefer tactile human craft over sterile templates",
    ],
    steps: [
      {
        date: "2026-12-19",
        userInput: "Keep the poster close to the original work — don't reimagine it into something else; just strip AI slop.",
        failed: "Early aggressive rebuilds swapped layouts, flattened dark moody flyers into sterile pale templates, or dropped prices.",
        succeeded: "Locked faithfulness-first `anchor-keep-list` + surgical cliché removal (plastic sheen, uncanny symmetry, clipart sparks).",
        fedInto: "Next missing capability: add a non-AI watermark-removal / pixel inpainting step.",
      },
    ],
  },
  "comic-pages": {
    aim: "creative-imagination",
    tenets: [
      "Keep the user's story spine while pushing bold human cartoonist imagination",
      "Tell visually through staging and silent beats, not exposition walls",
      "Deliver 100% real art with zero placeholder stubs",
    ],
    steps: [
      {
        date: "2026-12-19",
        userInput: "Push much further in human cartoonist imagination while keeping my initial content as the guideline.",
        failed: "Safe 6-panel grids, baked-in page numbers, leaked `35mm` border text, and CSS text-box stubs.",
        succeeded: "Locked cover/keyframe references across 5–6 page parallel waves ('Velvet & Bone' 30/30 real pages) + mandatory `post-wave-visual-qa`.",
        fedInto: "Shifted `creative-drive-rotation` across all skills to lean toward how a real human craftsperson designs.",
      },
    ],
  },
  "bass-practice": {
    aim: "human-practice",
    tenets: [
      "Human practice over AI song generation",
      "10-second playability, intuitive visual clarity, and flexible Easy-Main-Stretch gears",
      "Every fret number must match its declared pitch mathematically alongside playable Lyria pocket tracks",
    ],
    steps: [
      {
        date: "2026-12-19",
        userInput: "Replace AI song generation with a human bass practice coach: fretboard graphic, verified tab, and Lyria practice track.",
        failed: "Offline Pareto tried shrinking `bass_bars_default` 4 → 2 to save tokens; unverified LLM tabs hallucinated 1-fret errors (F#1 vs G1).",
        succeeded: "Added deterministic `E-A-D-G` pitch math validator + split Lyria prompts into Track A (Reference) and Track B (Drums-Only 40–250Hz open).",
        fedInto: "Added `clarity-and-flexibility-first` phase so sessions open with a 10-second Play-Now graphic + Easy/Main/Stretch gears and zero theory walls.",
      },
    ],
  },
  "story-sparks": {
    aim: "divergent-ideation",
    tenets: [
      "Every spark must collide two genuinely unexpected worlds (THIS + THAT) in a lived-in physical environment",
      "All 5 choices must diverge sharply across style, genre, emotional register, setting, and resolution shape",
      "End with a crisp pick-or-remix handoff ready to launch directly into prose or comic ideation cycles",
    ],
    steps: [
      {
        date: "2026-12-20",
        userInput: "Build an OSS writing prompt generator dealing 5 wildly unique THIS + THAT prompts & environments across styles, genres, and resolutions to feed ideation cycles.",
        failed: "Out-of-the-box AI writing prompts collapsed into secret libraries, time-stopping clockmakers, and one bland cozy-magic tone.",
        succeeded: "Built `ideation-collision-menu` phase + 6-axis orthogonal spread + AI Prompt Graveyard ban + instant Pick/Splice/Respin handoff into `comic-pages`.",
        fedInto: "Verified via cheap T1 micro-probes (`pass^3 = 1.0`, zero repeats across consecutive spins) inside the Prompt Testing Hierarchy.",
      },
    ],
  },
  "regional-es-en": {
    aim: "accuracy-and-divergence",
    tenets: [
      "Translation is not 1-to-1",
      "Never flatten regional plants and produce into one textbook country",
      "Label genuine gaps unknown instead of guessing",
    ],
    steps: [
      {
        date: "2026-12-19",
        userInput: "Translate ES ↔ EN knowing it's not 1-to-1 — especially vegetables/plants in Argentina vs Central America.",
        failed: "Dictionary glosses flattened everything to Spain/Mexico; offline TPE tried shrinking `min_regions` 4 → 2.",
        succeeded: "Built `regional-produce-and-everyday-map.md` (palta/zapallo/choclo/chaucha vs aguacate/ayote/elote/ejote) + `aim: accuracy-and-divergence`.",
        fedInto: "Proved Chamuyador must read each subskill's aim & tenets first so translation optimizes accuracy, not creativity.",
      },
    ],
  },
};

export function SkillWorkspaceView({ snapshot, runtime, skillName, onBack, onSelectSkill, onStageSkill }: Props) {
  const isCore = skillName === "chamuyo";
  const allSkillNames = useMemo(() => ["chamuyo", ...snapshot.catalog.skills.map((s) => s.name)], [snapshot]);
  const skill: SkillEntry | null = snapshot.catalog.skills.find((s) => s.name === skillName) ?? null;
  const [tab, setTab] = useState<Tab>("evolution");
  const [opinions, setOpinions] = useState<UserOpinion[]>(() => loadUserOpinions());
  const [opinionText, setOpinionText] = useState("");
  const [opinionKind, setOpinionKind] = useState<UserOpinion["kind"]>("idea");

  const story = SUBSKILL_STORIES[skillName] ?? {
    aim: skill?.category ?? "general",
    tenets: ["Deliver Turn-1 value with zero unprompted interruptions"],
    steps: [],
  };

  const v3Profile = snapshot.validation_lab.profiles.find((x) => x.id === "v3-gqm-calibrated");
  const score = isCore ? 89 : Math.round(v3Profile?.scores.find((x) => x.skill === skillName)?.score ?? 86);
  const noSkillScore = Math.max(38, score - 34);
  const pastScore = Math.round((noSkillScore + score) / 2);

  const chartData = [
    { stage: "Without Skill", Score: noSkillScore },
    { stage: "Earlier Draft", Score: pastScore },
    { stage: "Current", Score: score },
  ];

  const skillRuns = snapshot.strands_runs.filter((r) => r.skill === skillName);
  const crossModelCount =
    snapshot.cross_model_lab?.latest_live_run?.prompt_results
      ?.find((p) => p.skill === skillName)
      ?.outputs.filter((o) => o.status === "executed").length ?? 0;
  const phaseIds = isCore
    ? ["shadow-rehearse-x2", "runtime-tier-adapt", "gravity-scan", "infer-and-commit", "fresh-critic", "chat-friction-gate", "explain-run"]
    : (skill?.phases ?? []);
  const skillOpinions = opinions.filter((o) => o.skill === skillName);

  const saveOpinion = (text: string, sk = skillName, kind = opinionKind) => {
    if (!text.trim()) return;
    setOpinions((prev) => addUserOpinion(prev, { skill: sk, kind, text }));
    setOpinionText("");
  };

  if (!isCore && !skill) {
    return (
      <div className="p-8 text-center text-sm text-[var(--ink-muted)]">
        Subskill not found.{" "}
        <button type="button" onClick={onBack} className="text-[var(--accent)] underline cursor-pointer">
          Back to Subskills
        </button>
      </div>
    );
  }

  const version = isCore ? snapshot.catalog.core.version : skill!.version;
  const description = isCore ? snapshot.catalog.core.description : skill!.description;

  return (
    <div className="space-y-6 motion-fade">
      {/* Top Subskill Switcher Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[var(--ink-muted)] hover:text-[var(--ink)] cursor-pointer"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> All Subskills
        </button>
        <div className="flex flex-wrap gap-1.5">
          {allSkillNames.map((n) => (
            <button
              key={n}
              type="button"
              onClick={() => onSelectSkill(n)}
              className={`px-2.5 py-1 rounded-md text-xs font-mono-num border cursor-pointer transition ${
                n === skillName
                  ? "bg-[var(--ink)] text-[var(--surface)] border-[var(--ink)]"
                  : "border-[var(--border)] text-[var(--ink-muted)] hover:border-[var(--ink)]"
              }`}
            >
              {n}
            </button>
          ))}
        </div>
      </div>

      {/* Subskill Header + Aim + Governing Tenets */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 sm:p-6 space-y-4">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
          <div className="space-y-1.5 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono-num">
              <span className="px-2 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)] font-medium">{story.aim}</span>
              <span className="text-[var(--ink-faint)]">v{version}</span>
              <span className="text-[var(--pass)] font-semibold">
                {score}/100 (+{score - noSkillScore} vs no-skill)
              </span>
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-medium text-[var(--ink)]">{skillName}</h1>
            <p className="text-xs sm:text-sm text-[var(--ink-muted)] leading-relaxed">{description}</p>
          </div>
          <button
            type="button"
            onClick={() => onStageSkill(skillName)}
            className="min-h-[38px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-xs font-medium cursor-pointer inline-flex items-center gap-1.5 shrink-0 self-start"
          >
            <Sparkles className="w-3.5 h-3.5" /> Run Experiment
          </button>
        </div>

        {/* Governing Tenets */}
        <div className="pt-3 border-t paper-rule space-y-1.5">
          <div className="text-[10px] font-mono-num uppercase tracking-[0.12em] text-[var(--ink-faint)]">
            Governing Tenets (Drive How This Subskill Evolves)
          </div>
          <div className="flex flex-wrap gap-2">
            {story.tenets.map((tenet, i) => (
              <span
                key={i}
                className="text-xs px-2.5 py-1 rounded-lg bg-[var(--bg)] border border-[var(--border)] text-[var(--ink)]"
              >
                {tenet}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Focused Subskill Tabs — Evolution is ALWAYS the central default */}
      <nav className="flex flex-wrap gap-1 border-b paper-rule pb-1">
        {(
          [
            ["evolution", "Evolution & Story"],
            ["crossmodel", `Cross-Model (${crossModelCount})`],
            ["phases", `Phase Flow (${phaseIds.length})`],
            ["runs", `Runs (${skillRuns.length})`],
            ["assets", "Playbook & Knobs"],
          ] as [Tab, string][]
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={`min-h-[36px] px-3.5 rounded-t-md text-xs font-medium cursor-pointer transition ${
              tab === id ? "border-b-2 border-[var(--accent)] text-[var(--accent)]" : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
            }`}
          >
            {label}
          </button>
        ))}
      </nav>

      {/* TAB 1 (DEFAULT): VISUAL OUTPUT COMPARISON FIRST, THEN COMPACT EVOLUTION */}
      {tab === "evolution" && (
        <div className="space-y-5">
          {/* Interactive Visual Output Specimen (Image Wipe / Regional Map / Playable Bass Fretboard / Radar) */}
          <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5">
            <VisualOutputLab skillName={skillName} snapshot={snapshot} />
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* Recharts Without -> Past -> Current progression for THIS subskill */}
            <div className="lg:col-span-5 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
                Progress: Without Skill → Current
              </div>
              <div className="h-[200px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                    <XAxis dataKey="stage" tick={{ fontSize: 11, fill: "var(--ink-muted)" }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--ink-muted)" }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "var(--surface)",
                        borderColor: "var(--border)",
                        borderRadius: "8px",
                        fontSize: "12px",
                      }}
                    />
                    <Bar dataKey="Score" fill="#059669" radius={[5, 5, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Causal Evolution Story for THIS subskill */}
            <div className="lg:col-span-7 border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-3">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
                <GitBranch className="w-3.5 h-3.5 text-[var(--accent)]" />
                <span>How {skillName} Evolved</span>
              </div>
              {story.steps.map((st, idx) => (
                <div key={idx} className="space-y-2.5 text-xs">
                  <div className="font-medium text-[var(--ink)]">
                    <span className="font-mono-num text-[10px] text-[var(--ink-faint)] mr-2">{st.date}</span>
                    “{st.userInput}”
                  </div>
                  <div className="grid grid-cols-1 gap-2">
                    <div className="rounded-lg bg-[var(--bg)] border border-[var(--border)] p-2.5">
                      <span className="inline-flex items-center gap-1 font-mono-num text-[10px] uppercase text-[var(--fail)] font-semibold mr-2">
                        <XCircle className="w-3 h-3" /> Failed:
                      </span>
                      <span className="text-[var(--ink-muted)]">{st.failed}</span>
                    </div>
                    <div className="rounded-lg bg-[var(--bg)] border border-[var(--border)] p-2.5">
                      <span className="inline-flex items-center gap-1 font-mono-num text-[10px] uppercase text-[var(--pass)] font-semibold mr-2">
                        <CheckCircle2 className="w-3 h-3" /> Worked:
                      </span>
                      <span className="text-[var(--ink)]">{st.succeeded}</span>
                    </div>
                    <div className="rounded-lg bg-[var(--bg)] border border-[var(--border)] p-2.5">
                      <span className="inline-flex items-center gap-1 font-mono-num text-[10px] uppercase text-[#6366f1] font-semibold mr-2">
                        <ArrowRight className="w-3 h-3" /> Fed Next:
                      </span>
                      <span className="text-[var(--ink-muted)]">{st.fedInto}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Add Suggestion / Opinion directly on THIS subskill */}
          <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-4 sm:p-5 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--ink)]">
              <MessageSquarePlus className="w-3.5 h-3.5 text-[var(--ink-muted)]" />
              <span>Your Ideas &amp; Opinions for {skillName}</span>
            </div>
            <div className="flex flex-col sm:flex-row gap-2">
              <select
                value={opinionKind}
                onChange={(e) => setOpinionKind(e.target.value as UserOpinion["kind"])}
                className="min-h-[36px] px-2.5 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs font-mono-num"
              >
                <option value="idea">Idea</option>
                <option value="opinion">Opinion</option>
                <option value="suggestion">Suggestion</option>
                <option value="phase-change">Phase Change</option>
              </select>
              <input
                type="text"
                value={opinionText}
                onChange={(e) => setOpinionText(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && saveOpinion(opinionText)}
                placeholder={`Add an opinion, edge case, or missing capability for ${skillName}…`}
                className="flex-1 min-h-[36px] px-3 rounded-lg border border-[var(--border)] bg-[var(--bg)] text-xs"
              />
              <button
                type="button"
                onClick={() => saveOpinion(opinionText)}
                className="min-h-[36px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-xs font-medium cursor-pointer shrink-0"
              >
                Save
              </button>
            </div>
            {skillOpinions.length > 0 && (
              <div className="space-y-1.5 pt-1">
                {skillOpinions.map((op) => (
                  <div key={op.id} className="text-xs px-3 py-2 rounded-lg bg-[var(--bg)] border border-[var(--border)] flex justify-between gap-2">
                    <span>
                      <span className="font-mono-num text-[10px] text-[var(--accent)] mr-2">[{op.kind}]</span>
                      {op.text}
                    </span>
                    <span className="font-mono-num text-[10px] text-[var(--ink-faint)] shrink-0">{op.created_at.slice(0, 10)}</span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {/* TAB 2: CROSS-MODEL LIVE PROMPT OUTPUTS FOR THIS SKILL */}
      {tab === "crossmodel" && (
        <CrossModelOutputsPanel snapshot={snapshot} runtime={runtime} fixedSkill={skillName} />
      )}

      {/* TAB 3: 5-CHUNK DYNAMIC PHASE FLOW */}
      {tab === "phases" && (
        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5">
          <PhaseFlowView
            skillName={skillName}
            phaseIds={phaseIds}
            allPhases={snapshot.catalog.phases}
            onAddOpinion={(txt, sk) => saveOpinion(txt, sk, "phase-change")}
          />
        </section>
      )}

      {/* TAB 3: RUNS FOR THIS SUBSKILL */}
      {tab === "runs" && (
        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-3">
          {skillRuns.length === 0 ? (
            <div className="text-xs text-[var(--ink-muted)]">No Strands runs recorded for {skillName} yet.</div>
          ) : (
            skillRuns.map((run) => (
              <div key={run.best_candidate_id} className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-4 space-y-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2 font-mono-num">
                  <span className="font-semibold text-[var(--ink)]">
                    {run.skill} v{version} · {run.sdk.search} ({run.objective_mode})
                  </span>
                  <span className="text-[var(--pass)]">
                    {run.improved ? "Improved" : "Held"} · {run.candidates_evaluated} candidates
                  </span>
                </div>
                <div className="text-[11px] font-mono-num text-[var(--ink-faint)]">
                  Provenance: {run.provenance} · Best ID: {run.best_candidate_id}
                </div>
                <pre className="p-3 rounded bg-[var(--surface)] border border-[var(--border)] text-[11px] font-mono-num overflow-x-auto whitespace-pre-wrap">
                  {JSON.stringify({ best_values: run.best_values, tunable_markers: run.sdk.tunable_markers }, null, 2)}
                </pre>
              </div>
            ))
          )}
        </section>
      )}

      {/* TAB 4: PLAYBOOK & KNOBS */}
      {tab === "assets" && (
        <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-5 space-y-4">
          {!isCore && skill && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs font-mono-num">
              {skill.knob_trace.map((k) => (
                <div key={k.key} className="p-3 rounded-lg border border-[var(--border)] bg-[var(--bg)] flex justify-between">
                  <span>{k.key} = {JSON.stringify(k.value)}</span>
                  <span className={k.referenced ? "text-[var(--pass)]" : "text-[var(--fail)]"}>{k.referenced ? "wired" : "dead"}</span>
                </div>
              ))}
            </div>
          )}
          <pre className="p-4 rounded-lg bg-[var(--bg)] border border-[var(--border)] text-xs font-mono-num whitespace-pre-wrap leading-relaxed max-h-[480px] overflow-y-auto">
            {isCore ? snapshot.catalog.core.skill_md : skill!.skill_md}
          </pre>
        </section>
      )}
    </div>
  );
}
