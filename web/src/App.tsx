import { useEffect, useState } from "react";
import { Activity, Columns2, Database, FlaskConical, Globe, Moon, Sun } from "lucide-react";
import snapshotRaw from "./generated/snapshot.json";
import { AgentsView } from "./components/AgentsView";
import { CompareView } from "./components/CompareView";
import { DbDriveView } from "./components/DbDriveView";
import { DetachedLabView } from "./components/DetachedLabView";
import { EvolutionView } from "./components/EvolutionView";
import { RadarView } from "./components/RadarView";
import { SkillWorkspaceView } from "./components/SkillWorkspaceView";
import { StudioView } from "./components/StudioView";
import { COPY, type Lang } from "./lib/i18n";
import { detectHostEnvironment, probeBridgeHealth, probeSameOriginBridge, type RuntimeCapabilities } from "./lib/runtimeProbe";
import {
  loadChangeQueue,
  loadDetachedResults,
  loadDetachedSpecs,
  loadDismissedOpps,
  saveChangeQueue,
  saveDismissedOpps,
  type ChangePacket,
} from "./lib/store";
import type { DetachedResultBundle, DetachedSpec, Snapshot } from "./lib/types";

const snapshot = snapshotRaw as unknown as Snapshot;

type Route =
  | { view: "studio" }
  | { view: "skill"; name: string }
  | { view: "evolution" }
  | { view: "compare" }
  | { view: "lab"; tab: "detached" | "fleet"; skill?: string }
  | { view: "db" }
  | { view: "radar" };

function parseHash(): Route {
  const h = window.location.hash.replace(/^#\/?/, "");
  if (h.startsWith("skill/")) return { view: "skill", name: decodeURIComponent(h.slice(6)) };
  if (h === "agents") return { view: "lab", tab: "fleet" };
  if (h === "evolution" || h === "showcase" || h === "deslop") return { view: "evolution" };
  if (h === "compare") return { view: "compare" };
  if (h === "db" || h === "sync") return { view: "db" };
  if (h.startsWith("lab")) {
    const parts = h.split("?");
    const params = new URLSearchParams(parts[1] || "");
    const tab = params.get("tab") === "fleet" ? "fleet" : "detached";
    return { view: "lab", tab, skill: params.get("skill") || undefined };
  }
  if (h === "radar") return { view: "radar" };
  return { view: "studio" };
}

export function App() {
  const [route, setRoute] = useState<Route>(() => parseHash());
  const [lang, setLang] = useState<Lang>(() => (localStorage.getItem("chamuyador.lang") === "es" ? "es" : "en"));
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    localStorage.getItem("chamuyador.theme") === "dark" ? "dark" : "light"
  );
  const [runtime, setRuntime] = useState<RuntimeCapabilities>(() =>
    detectHostEnvironment(window.location.hostname, navigator.userAgent, document.referrer, false, null)
  );
  const [specs, setSpecs] = useState<DetachedSpec[]>([snapshot.sample_detached_spec]);
  const [results, setResults] = useState<DetachedResultBundle[]>([]);
  const [dismissed, setDismissed] = useState<string[]>(() => loadDismissedOpps());
  const [changeQueue, setChangeQueue] = useState<ChangePacket[]>(() => loadChangeQueue());

  const t = COPY[lang];

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("chamuyador.theme", theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem("chamuyador.lang", lang);
  }, [lang]);

  useEffect(() => {
    const onHash = () => setRoute(parseHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    void loadDetachedSpecs(snapshot.sample_detached_spec).then(setSpecs);
    void loadDetachedResults().then(setResults);
    void probeSameOriginBridge().then((bridge) => {
      if (bridge) {
        setRuntime(detectHostEnvironment(window.location.hostname, navigator.userAgent, document.referrer, false, null, bridge));
      }
    });
  }, []);

  const navigate = (next: Route) => {
    if (next.view === "studio") window.location.hash = "#/";
    else if (next.view === "skill") window.location.hash = `#/skill/${encodeURIComponent(next.name)}`;
    else if (next.view === "evolution") window.location.hash = "#/evolution";
    else if (next.view === "compare") window.location.hash = "#/compare";
    else if (next.view === "lab") {
      if (next.tab === "fleet") window.location.hash = "#/agents";
      else window.location.hash = next.skill ? `#/lab?skill=${encodeURIComponent(next.skill)}` : "#/lab";
    } else if (next.view === "db") window.location.hash = "#/db";
    else if (next.view === "radar") window.location.hash = "#/radar";
    setRoute(next);
    window.scrollTo({ top: 0 });
  };

  const handleTestBridge = async (url: string): Promise<boolean> => {
    const ok = await probeBridgeHealth(url);
    setRuntime(detectHostEnvironment(window.location.hostname, navigator.userAgent, document.referrer, ok, ok ? url : null));
    return ok;
  };

  const handleDismiss = (id: string) => {
    const next = [...dismissed, id];
    setDismissed(next);
    saveDismissedOpps(next);
  };

  const handleQueueChange = (items: ChangePacket[]) => {
    setChangeQueue(items);
    saveChangeQueue(items);
  };

  const skillNav = ["chamuyo", ...snapshot.catalog.skills.map((s) => s.name)];

  return (
    <div className="min-h-screen flex flex-col">
      <a href="#main-content" className="skip-link">
        {t.skipLink}
      </a>

      {/* Zero-Sidebar Floating Frosted Top Navigation: All + Direct Skill Jump */}
      <header className="sticky top-0 z-30 bg-[var(--surface)]/88 backdrop-blur-md border-b paper-rule">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between gap-3">
          {/* Brand + All / Direct Skill Pills */}
          <div className="flex items-center gap-3 min-w-0 overflow-x-auto no-scrollbar">
            <button
              type="button"
              onClick={() => navigate({ view: "studio" })}
              className="font-display text-2xl font-medium tracking-tight text-[var(--ink)] leading-none cursor-pointer shrink-0 mr-1"
              title="All Skills"
            >
              Ch<span className="text-[var(--accent)]">.</span>
            </button>

            <nav aria-label="Skill navigation" className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => navigate({ view: "studio" })}
                className={`px-3 py-1.5 rounded-full text-xs font-medium cursor-pointer transition whitespace-nowrap ${
                  route.view === "studio"
                    ? "bg-[var(--ink)] text-[var(--surface)]"
                    : "text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)] hover:text-[var(--ink)]"
                }`}
              >
                All
              </button>
              {skillNav.map((name) => {
                const active = route.view === "skill" && route.name === name;
                return (
                  <button
                    key={name}
                    type="button"
                    onClick={() => navigate({ view: "skill", name })}
                    className={`px-3 py-1.5 rounded-full text-xs font-mono-num cursor-pointer transition whitespace-nowrap ${
                      active
                        ? "bg-[var(--accent)] text-white font-semibold"
                        : "text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)] hover:text-[var(--ink)]"
                    }`}
                  >
                    {name}
                  </button>
                );
              })}
            </nav>
          </div>

          {/* Subtle Utility Actions on the Right */}
          <div className="flex items-center gap-1 shrink-0">
            <button
              type="button"
              onClick={() => navigate({ view: "evolution" })}
              title={t.showcase}
              className={`p-2 rounded-lg cursor-pointer transition ${
                route.view === "evolution" ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)]"
              }`}
            >
              <Activity className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => navigate({ view: "compare" })}
              title={t.compare}
              className={`p-2 rounded-lg cursor-pointer transition ${
                route.view === "compare" ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)]"
              }`}
            >
              <Columns2 className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => navigate({ view: "lab", tab: "detached" })}
              title={t.lab}
              className={`p-2 rounded-lg cursor-pointer transition ${
                route.view === "lab" ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)]"
              }`}
            >
              <FlaskConical className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => navigate({ view: "db" })}
              title={t.sync}
              className={`p-2 rounded-lg cursor-pointer transition ${
                route.view === "db" ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)]"
              }`}
            >
              <Database className="w-4 h-4" />
            </button>
            <span className="w-px h-4 bg-[var(--border)] mx-1" />
            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "es" : "en")}
              aria-label="Toggle language"
              className="px-2 py-1.5 rounded-lg text-[11px] font-mono-num text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)] inline-flex items-center gap-1 cursor-pointer"
            >
              <Globe className="w-3.5 h-3.5" /> {lang.toUpperCase()}
            </button>
            <button
              type="button"
              onClick={() => setTheme(theme === "light" ? "dark" : "light")}
              aria-label="Toggle theme"
              className="p-2 rounded-lg text-[var(--ink-muted)] hover:bg-[var(--surface-subtle)] cursor-pointer"
            >
              {theme === "light" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
            </button>
          </div>
        </div>
      </header>

      {/* Full-Width Spatial Canvas Workspace (Zero Sidebar!) */}
      <main id="main-content" className="flex-1 min-w-0 px-4 py-5 sm:px-6 lg:px-8 max-w-[1440px] w-full mx-auto">
        {route.view === "studio" && (
          <StudioView
            snapshot={snapshot}
            lang={lang}
            runtime={runtime}
            onSelectSkill={(name) => navigate({ view: "skill", name })}
            onOpenLab={() => navigate({ view: "lab", tab: "detached" })}
            onOpenShowcase={() => navigate({ view: "evolution" })}
          />
        )}
        {route.view === "skill" && (
          <SkillWorkspaceView
            snapshot={snapshot}
            runtime={runtime}
            skillName={route.name}
            onBack={() => navigate({ view: "studio" })}
            onSelectSkill={(name) => navigate({ view: "skill", name })}
            onStageSkill={(name) => navigate({ view: "lab", tab: "detached", skill: name })}
          />
        )}
        {route.view === "evolution" && <EvolutionView snapshot={snapshot} />}
        {route.view === "compare" && (
          <CompareView
            snapshot={snapshot}
            runtime={runtime}
            onOpenLab={() => navigate({ view: "lab", tab: "detached" })}
          />
        )}
        {route.view === "lab" && (
          <div className="space-y-6 motion-fade">
            <div className="inline-flex rounded-lg border border-[var(--border)] bg-[var(--surface)] p-1 text-xs">
              <button
                type="button"
                onClick={() => navigate({ view: "lab", tab: "detached", skill: route.skill })}
                className={`min-h-[38px] px-4 rounded-md font-medium cursor-pointer transition ${
                  route.tab === "detached" ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
                }`}
              >
                Experiments &amp; SOTA Compare
              </button>
              <button
                type="button"
                onClick={() => navigate({ view: "lab", tab: "fleet" })}
                className={`min-h-[38px] px-4 rounded-md font-medium cursor-pointer transition ${
                  route.tab === "fleet" ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
                }`}
              >
                7-Agent Fleet
              </button>
            </div>
            {route.tab === "fleet" ? (
              <AgentsView
                snapshot={snapshot}
                runtime={runtime}
                onStageSelfOptimize={() => navigate({ view: "lab", tab: "detached", skill: "chamuyador-self" })}
                onOpenDb={() => navigate({ view: "db" })}
              />
            ) : (
              <DetachedLabView
                snapshot={snapshot}
                runtime={runtime}
                initialSkill={route.skill}
                specs={specs}
                results={results}
                onSpecsChange={setSpecs}
                onResultsChange={setResults}
                onTestBridge={handleTestBridge}
              />
            )}
          </div>
        )}
        {route.view === "db" && <DbDriveView snapshot={snapshot} specs={specs} />}
        {route.view === "radar" && (
          <RadarView
            snapshot={snapshot}
            dismissed={dismissed}
            onDismiss={handleDismiss}
            changeQueue={changeQueue}
            onQueueChange={handleQueueChange}
          />
        )}
      </main>
    </div>
  );
}
export default App;
