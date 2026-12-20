import { useEffect, useState } from "react";
import { CloudUpload, Database, Download, FolderSync, GitCommitHorizontal, HardDriveDownload, History, LogOut, RefreshCw, RotateCcw } from "lucide-react";
import {
  amplifyDb,
  commitVersionToDb,
  fetchAllAmplifyDbData,
  getAmplifyDbConfig,
  recordDriveSyncLog,
  seedAmplifyDbFromSnapshot,
  type DbEventRow,
  type DbExperimentRow,
  type DbInstanceRow,
  type DbSyncLogRow,
  type DbVersionRow,
} from "../lib/amplifyDb";
import { buildChamuyoDownloadSync, triggerJsonDownload } from "../lib/chamuyoSync";
import {
  ensureChamuyoBusTree,
  getSavedGoogleClientId,
  pullBusFiles,
  requestDriveAccessToken,
  saveGoogleClientId,
  uploadPlainFile,
} from "../lib/googleDrive";
import type { DetachedSpec, Snapshot } from "../lib/types";

interface Props {
  snapshot: Snapshot;
  specs: DetachedSpec[];
}

type DbTab = "history" | "events" | "drive" | "sync";

export function DbDriveView({ snapshot, specs }: Props) {
  const cfg = getAmplifyDbConfig();
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [authChecking, setAuthChecking] = useState(cfg.configured);
  const [authMode, setAuthMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [authBusy, setAuthBusy] = useState(false);

  const [tab, setTab] = useState<DbTab>("history");
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [instances, setInstances] = useState<DbInstanceRow[]>([]);
  const [versions, setVersions] = useState<DbVersionRow[]>([]);
  const [experiments, setExperiments] = useState<DbExperimentRow[]>([]);
  const [events, setEvents] = useState<DbEventRow[]>([]);
  const [syncLogs, setSyncLogs] = useState<DbSyncLogRow[]>([]);

  const [kindFilter, setKindFilter] = useState("all");
  const [searchText, setSearchText] = useState("");
  const [selectedVer, setSelectedVer] = useState<DbVersionRow | null>(null);
  const [eventFilter, setEventFilter] = useState("all");

  // Google Drive state (user's own OAuth Client ID, zero hardcoded secrets!)
  const [googleClientId, setGoogleClientId] = useState(() => getSavedGoogleClientId());
  const [driveToken, setDriveToken] = useState<string | null>(null);
  const [driveFolderId, setDriveFolderId] = useState<string | null>(null);
  const [newPhaseName, setNewPhaseName] = useState("gravity-scan-refined");
  const [newPhaseBody, setNewPhaseBody] = useState("Name the top cliché before drafting. Anchor physical details and state at least two non-goals silently.");

  const refreshDb = async () => {
    const data = await fetchAllAmplifyDbData();
    if (data.error) {
      setStatus(`Database read error: ${data.error}`);
      return;
    }
    setInstances(data.instances);
    setVersions(data.versions);
    setExperiments(data.experiments);
    setEvents(data.events);
    setSyncLogs(data.syncLogs);
    if (!selectedVer && data.versions[0]) setSelectedVer(data.versions[0]);
  };

  useEffect(() => {
    const client = amplifyDb();
    if (!client) {
      setAuthChecking(false);
      return;
    }
    void client.auth.getSession().then(({ data }) => {
      const u = data?.session?.user?.email ?? null;
      setUserEmail(u);
      setAuthChecking(false);
      if (u) void refreshDb();
    });
  }, []);

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    const client = amplifyDb();
    if (!client) return;
    setAuthBusy(true);
    setStatus(null);
    try {
      if (authMode === "signup") {
        const res = await client.auth.signUp.email({ email, password, name: displayName || email.split("@")[0] });
        if (res.error) throw new Error(res.error.message || res.error.code);
      }
      const sin = await client.auth.signIn.email({ email, password });
      if (sin.error) throw new Error(sin.error.message || sin.error.code);
      setUserEmail(email);
      setPassword("");
      setStatus("Signed in to your private Amplify Gen 3 Postgres database.");
      await refreshDb();
    } catch (err) {
      setStatus(`Sign-in failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setAuthBusy(false);
    }
  };

  const handleSignOut = async () => {
    const client = amplifyDb();
    if (!client) return;
    await client.auth.signOut();
    setUserEmail(null);
    setInstances([]);
    setVersions([]);
    setExperiments([]);
    setEvents([]);
    setSyncLogs([]);
    setStatus("Signed out.");
  };

  const handleSeedAll = async () => {
    setBusy(true);
    const res = await seedAmplifyDbFromSnapshot(snapshot);
    setBusy(false);
    if (res.error) setStatus(res.error);
    else {
      setStatus(`Snapshotted ${res.inserted} Chamuyo assets (core, 12 skills, 31 phases, 7 contracts, 12 kits, rubrics, references & scripts) into Amplify Postgres.`);
      await refreshDb();
    }
  };

  const handleRestoreVersion = async (row: DbVersionRow) => {
    setBusy(true);
    const latestSame = versions.find((v) => v.repo_path === row.repo_path);
    const res = await commitVersionToDb({
      repo_path: row.repo_path,
      parent_sha: latestSame?.commit_sha ?? null,
      restored_from_sha: row.commit_sha,
      version_tag: row.version_tag,
      kind: row.kind,
      content: row.content,
      author_agent: "steward",
      commit_message: `Restore ${row.repo_path} from commit ${row.commit_sha}`,
      provenance: "rollback-commit",
      source: "amplify-db",
    });
    setBusy(false);
    if (res.error) setStatus(res.error);
    else {
      setStatus(`Created new HEAD commit ${res.row?.commit_sha} restoring ${row.repo_path} from ${row.commit_sha}.`);
      await refreshDb();
    }
  };

  const handleDownloadChamuyoSync = async () => {
    const bundle = await buildChamuyoDownloadSync(versions, snapshot);
    triggerJsonDownload(`chamuyo-sync-head-${bundle.head_sha}.json`, bundle);
    if (userEmail) {
      await recordDriveSyncLog({
        direction: "download_for_chamuyo",
        drive_folder_id: driveFolderId,
        items_count: bundle.skills.length + bundle.phases.length + bundle.contracts.length + bundle.assets.length,
        status: "ok",
        detail: { head_sha: bundle.head_sha, source: bundle.source },
      });
      await refreshDb();
    }
    setStatus(`Downloaded slim sync bundle (${bundle.skills.length} skills, ${bundle.phases.length} phases, ${bundle.assets.length} assets, head ${bundle.head_sha}).`);
  };

  const handleConnectDrive = async () => {
    try {
      saveGoogleClientId(googleClientId);
      const token = await requestDriveAccessToken(googleClientId);
      setDriveToken(token);
      const { rootId } = await ensureChamuyoBusTree(token);
      setDriveFolderId(rootId);
      setStatus(`Connected Google Drive (chamuyazos folder ID: ${rootId}).`);
    } catch (err) {
      setStatus(`Drive connection error: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const handlePullDriveToDb = async () => {
    if (!driveToken) return;
    setBusy(true);
    try {
      const { rootId, files, rejected } = await pullBusFiles(driveToken);
      setDriveFolderId(rootId);
      let backed = 0;
      const client = amplifyDb();
      if (userEmail && client) {
        for (const f of files) {
          if (f.content == null) continue;
          const isPhase = f.name.endsWith(".md");
          if (isPhase) {
            await commitVersionToDb({
              repo_path: `chamuyo-drive/${f.folderPath}/${f.name}`,
              parent_sha: null,
              restored_from_sha: null,
              version_tag: snapshot.version,
              kind: f.folderPath?.includes("phase") ? "phase" : "reference",
              content: f.content,
              author_agent: "drive-pull",
              commit_message: `Backed up from Google Drive (${f.folderPath}/${f.name})`,
              provenance: "drive-sync",
              source: "drive",
            });
          } else {
            const { data: s } = await client.auth.getSession();
            const uid = s?.session?.user?.id;
            if (uid) {
              await client.from("run_events").upsert(
                {
                  owner_id: uid,
                  event_key: `drive-${f.id}-${f.modifiedTime ?? ""}`,
                  event_kind: f.name.includes("fail") ? "failure" : "run",
                  skill: f.name.replace(/\.(json|jsonl|txt)$/i, "").slice(0, 40),
                  phase_id: f.folderPath ?? "root",
                  signal: null,
                  delta: null,
                  summary: `Drive backup: ${f.folderPath}/${f.name}`,
                  source: "drive",
                  payload: { drive_file_id: f.id, preview: f.content.slice(0, 2000) },
                },
                { onConflict: "owner_id,event_key" }
              );
            }
          }
          backed += 1;
        }
        await recordDriveSyncLog({
          direction: "pull_from_drive",
          drive_folder_id: rootId,
          items_count: backed,
          status: rejected.length ? "partial_rejected_gdocs" : "ok",
          detail: { rejected },
        });
        await refreshDb();
      }
      setStatus(`Pulled ${files.length} plain-text file(s) from Google Drive (${backed} backed up into Amplify DB; ${rejected.length} proprietary doc(s) rejected).`);
    } catch (err) {
      setStatus(`Drive pull failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const handlePushPhaseAndExperiment = async () => {
    if (!driveToken) return;
    setBusy(true);
    try {
      const { rootId, folders } = await ensureChamuyoBusTree(driveToken);
      setDriveFolderId(rootId);
      const safeName = newPhaseName.replace(/[^a-z0-9\-_]/gi, "-").toLowerCase() || "refined-phase";
      await uploadPlainFile(driveToken, folders["bus/pack/history"], `${safeName}.md`, newPhaseBody, false);
      const latestSpec = specs[0] ?? snapshot.sample_detached_spec;
      await uploadPlainFile(driveToken, folders["bus/inbox/bedrock_ergo_batch"], `${latestSpec.experiment_id}.json`, JSON.stringify(latestSpec, null, 2), true);
      if (userEmail) {
        await commitVersionToDb({
          repo_path: `chamuyo/shared/phases/${safeName}.md`,
          parent_sha: null,
          restored_from_sha: null,
          version_tag: snapshot.version,
          kind: "phase",
          content: newPhaseBody,
          author_agent: "steward",
          commit_message: `Refined phase ${safeName} pushed to Google Drive`,
          provenance: "drive-push",
          source: "drive",
        });
        await recordDriveSyncLog({
          direction: "push_to_drive",
          drive_folder_id: rootId,
          items_count: 2,
          status: "ok",
          detail: { phase: `${safeName}.md`, experiment: latestSpec.experiment_id },
        });
        await refreshDb();
      }
      setStatus(`Wrote ${safeName}.md and ${latestSpec.experiment_id}.json to Google Drive chamuyazos/bus/.`);
    } catch (err) {
      setStatus(`Drive push failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const handleRestoreDriveFromDb = async () => {
    if (!driveToken) return;
    setBusy(true);
    try {
      const { rootId, folders } = await ensureChamuyoBusTree(driveToken);
      setDriveFolderId(rootId);
      const bundle = await buildChamuyoDownloadSync(versions, snapshot);
      await uploadPlainFile(driveToken, folders["bus/snapshots"], `chamuyo-restored-${bundle.head_sha}.json`, JSON.stringify(bundle, null, 2), true);
      await uploadPlainFile(driveToken, folders["bus/pack"], "active_manifest.json", JSON.stringify({ version: bundle.version, head_sha: bundle.head_sha, restored_at: bundle.generated_at, source: bundle.source }, null, 2), true);
      let expCount = 0;
      for (const e of experiments.slice(0, 10)) {
        await uploadPlainFile(driveToken, folders["bus/inbox/bedrock_ergo_batch"], `${e.experiment_id}.json`, JSON.stringify(e.spec_json, null, 2), true);
        expCount += 1;
      }
      if (userEmail) {
        await recordDriveSyncLog({
          direction: "restore_drive_from_vault",
          drive_folder_id: rootId,
          items_count: 2 + expCount,
          status: "ok",
          detail: { head_sha: bundle.head_sha, restored_experiments: expCount },
        });
        await refreshDb();
      }
      setStatus(`Restored Google Drive chamuyazos/ from Amplify DB (head ${bundle.head_sha}, ${expCount} experiment specs).`);
    } catch (err) {
      setStatus(`Drive restore failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setBusy(false);
    }
  };

  const filteredVersions = versions.filter((v) => {
    if (kindFilter !== "all" && v.kind !== kindFilter) return false;
    const q = searchText.trim().toLowerCase();
    return !q || v.repo_path.toLowerCase().includes(q) || v.commit_message.toLowerCase().includes(q) || v.commit_sha.includes(q);
  });
  const filteredEvents = eventFilter === "all" ? events : events.filter((e) => e.event_kind === eventFilter);

  return (
    <div className="space-y-8 motion-fade">
      <header className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div className="space-y-1.5 max-w-2xl">
          <div className="text-[11px] font-mono-num uppercase tracking-[0.14em] text-[var(--pass)]">
            Free Built-In Amplify Gen 3 Postgres · Git-Style Version History
          </div>
          <h1 className="font-display text-4xl font-medium">Amplify DB &amp; Drive</h1>
          <p className="text-sm text-[var(--ink-muted)] leading-relaxed">
            Your permanent repository of Chamuyo snapshots, every asset, past experiments, failures, and interactions — stored in the free Amplify Postgres database so history survives even if Google Drive is wiped.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void handleDownloadChamuyoSync()}
          className="min-h-[42px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] text-sm font-medium cursor-pointer inline-flex items-center gap-2 whitespace-nowrap shrink-0 self-start lg:self-auto"
        >
          <HardDriveDownload className="w-4 h-4" /> Download Sync for chamuyo
        </button>
      </header>

      {/* Amplify DB Auth & Status Panel */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Database className="w-4 h-4 text-[var(--accent)]" />
            <h2 className="font-display text-2xl font-medium">Amplify Postgres Database</h2>
          </div>
          <span className="font-mono-num text-xs text-[var(--ink-muted)]">
            {!cfg.configured ? "Local preview (env vars injected on Amplify deploy)" : authChecking ? "Checking session…" : userEmail ? `Signed in: ${userEmail}` : "Signed out (row-level security active)"}
          </span>
        </div>

        {!cfg.configured ? (
          <p className="text-xs text-[var(--ink-muted)] leading-relaxed">
            This build has no <code className="font-mono-num">AMPLIFY_BACKEND_URL</code> inlined yet. Once deployed on AWS Amplify Gen 3 (or started with <code className="font-mono-num">aws amplifygen3 local run</code>), your free Postgres database connects automatically with owner-only RLS policies. You can still use <strong>Download Sync for chamuyo</strong> and Google Drive sync right away.
          </p>
        ) : userEmail ? (
          <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex flex-wrap gap-5 font-mono-num text-[var(--ink-muted)]">
              <span>{instances.length} instance(s)</span>
              <span>{versions.length} version commit(s)</span>
              <span>{experiments.length} experiment(s)</span>
              <span>{events.length} historical event(s)</span>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" disabled={busy} onClick={() => void handleSeedAll()} className="min-h-[36px] px-3 rounded border border-[var(--accent)] text-[var(--accent)] font-medium cursor-pointer inline-flex items-center gap-1.5">
                <CloudUpload className="w-3.5 h-3.5" /> Snapshot All Chamuyo Assets
              </button>
              <button type="button" disabled={busy} onClick={() => void refreshDb()} className="min-h-[36px] px-3 rounded border paper-rule cursor-pointer inline-flex items-center gap-1.5">
                <RefreshCw className="w-3.5 h-3.5" /> Refresh
              </button>
              <button type="button" onClick={() => void handleSignOut()} className="min-h-[36px] px-3 rounded border paper-rule text-[var(--ink-muted)] cursor-pointer inline-flex items-center gap-1.5">
                <LogOut className="w-3.5 h-3.5" /> Sign out
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={(e) => void handleAuth(e)} className="grid grid-cols-1 sm:grid-cols-4 gap-2.5 text-xs items-end">
            {authMode === "signup" && (
              <label className="space-y-1">
                <span className="font-mono-num text-[var(--ink-faint)]">Name</span>
                <input type="text" value={displayName} onChange={(e) => setDisplayName(e.target.value)} className="w-full min-h-[38px] px-3 rounded border paper-rule bg-[var(--bg)]" />
              </label>
            )}
            <label className="space-y-1">
              <span className="font-mono-num text-[var(--ink-faint)]">Email</span>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full min-h-[38px] px-3 rounded border paper-rule bg-[var(--bg)]" />
            </label>
            <label className="space-y-1">
              <span className="font-mono-num text-[var(--ink-faint)]">Password (≥10 chars)</span>
              <input type="password" required minLength={10} value={password} onChange={(e) => setPassword(e.target.value)} className="w-full min-h-[38px] px-3 rounded border paper-rule bg-[var(--bg)]" />
            </label>
            <div className="flex gap-2">
              <button type="submit" disabled={authBusy} className="flex-1 min-h-[38px] px-3 rounded bg-[var(--ink)] text-[var(--surface)] font-medium cursor-pointer">
                {authBusy ? "…" : authMode === "signin" ? "Sign in" : "Create account"}
              </button>
              <button type="button" onClick={() => setAuthMode(authMode === "signin" ? "signup" : "signin")} className="min-h-[38px] px-2.5 rounded border paper-rule cursor-pointer whitespace-nowrap">
                {authMode === "signin" ? "Sign up" : "Sign in"}
              </button>
            </div>
          </form>
        )}
      </section>

      {status && (
        <div role="status" aria-live="polite" className="border border-[var(--accent)]/40 bg-[var(--accent-soft)]/50 rounded-lg px-4 py-3 text-xs text-[var(--ink)]">
          {status}
        </div>
      )}

      {/* Sub-Tabs */}
      <nav className="flex flex-wrap gap-1 border-b paper-rule pb-1" aria-label="Database and Drive sections">
        {(
          [
            ["history", "Version History", GitCommitHorizontal],
            ["events", "Runs & Failures", History],
            ["drive", "Google Drive Sync", FolderSync],
            ["sync", "Download Sync", Download],
          ] as [DbTab, string, typeof History][]
        ).map(([id, label, Icon]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            aria-current={tab === id ? "page" : undefined}
            className={`min-h-[38px] px-3 rounded-t-md text-xs font-medium cursor-pointer inline-flex items-center gap-1.5 whitespace-nowrap ${
              tab === id ? "border-b-2 border-[var(--accent)] text-[var(--accent)]" : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
            }`}
          >
            <Icon className="w-3.5 h-3.5" /> {label}
          </button>
        ))}
      </nav>

      {/* Tab Content */}
      <section className="border border-[var(--border)] rounded-xl bg-[var(--surface)] p-6">
        {tab === "history" && (
          <div className="space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex flex-wrap gap-1 text-xs">
                {["all", "skill", "phase", "contract", "kit", "reference", "rubric", "matrix", "script"].map((k) => (
                  <button key={k} type="button" onClick={() => setKindFilter(k)} className={`px-2.5 py-1 rounded cursor-pointer ${kindFilter === k ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"}`}>
                    {k}
                  </button>
                ))}
              </div>
              <input
                type="search"
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                placeholder="Search path, message, or SHA…"
                className="sm:w-64 min-h-[34px] px-3 rounded border paper-rule bg-[var(--bg)] text-xs font-mono-num"
              />
            </div>

            {filteredVersions.length === 0 ? (
              <p className="text-xs text-[var(--ink-muted)] py-8 text-center">
                No version commits loaded yet. Sign in above and click <strong>Snapshot All Chamuyo Assets</strong> to populate your free Amplify Postgres history.
              </p>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-5 gap-4">
                <ul className="lg:col-span-2 divide-y divide-[var(--border-soft)] max-h-[440px] overflow-y-auto text-xs border paper-rule rounded-lg">
                  {filteredVersions.map((v) => (
                    <li key={v.commit_sha}>
                      <button
                        type="button"
                        onClick={() => setSelectedVer(v)}
                        className={`w-full text-left p-3 cursor-pointer space-y-0.5 ${selectedVer?.commit_sha === v.commit_sha ? "bg-[var(--accent-soft)]/50" : "hover:bg-[var(--surface-subtle)]/50"}`}
                      >
                        <div className="font-mono-num font-semibold text-[var(--ink)] truncate">{v.repo_path}</div>
                        <div className="font-mono-num text-[11px] text-[var(--ink-faint)]">
                          {v.commit_sha.slice(0, 10)} · {v.kind} · {v.source}
                          {v.restored_from_sha ? ` · restored from ${v.restored_from_sha.slice(0, 8)}` : ""}
                        </div>
                        <div className="text-[var(--ink-muted)] truncate">{v.commit_message}</div>
                      </button>
                    </li>
                  ))}
                </ul>
                <div className="lg:col-span-3 space-y-3">
                  {selectedVer ? (
                    <>
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div className="font-mono-num">
                          <strong>{selectedVer.repo_path}</strong> @ {selectedVer.commit_sha}
                        </div>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void handleRestoreVersion(selectedVer)}
                          className="min-h-[34px] px-3 rounded border border-[var(--accent)] text-[var(--accent)] font-medium cursor-pointer inline-flex items-center gap-1.5"
                        >
                          <RotateCcw className="w-3.5 h-3.5" /> Restore as New HEAD
                        </button>
                      </div>
                      <pre className="p-4 rounded-lg bg-[var(--bg)] border paper-rule text-[11px] font-mono-num whitespace-pre-wrap max-h-[390px] overflow-y-auto leading-relaxed">
                        {selectedVer.content}
                      </pre>
                    </>
                  ) : null}
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "events" && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-1 text-xs">
              {["all", "run", "failure", "negative_memory", "interaction", "reflection", "drift", "decay"].map((k) => (
                <button key={k} type="button" onClick={() => setEventFilter(k)} className={`px-2.5 py-1 rounded cursor-pointer ${eventFilter === k ? "bg-[var(--ink)] text-[var(--surface)]" : "text-[var(--ink-muted)]"}`}>
                  {k}
                </button>
              ))}
            </div>
            {filteredEvents.length === 0 ? (
              <p className="text-xs text-[var(--ink-muted)] py-8 text-center">No stored events yet. Sign in and snapshot assets or pull from Google Drive.</p>
            ) : (
              <ul className="divide-y divide-[var(--border-soft)] text-xs">
                {filteredEvents.map((ev) => (
                  <li key={ev.event_key} className="py-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="space-y-0.5">
                      <div className="font-medium text-[var(--ink)]">{ev.summary}</div>
                      <div className="font-mono-num text-[11px] text-[var(--ink-faint)]">
                        {ev.event_kind} · {ev.skill} · {ev.phase_id ?? "—"} · {ev.source}
                      </div>
                    </div>
                    {ev.delta !== null && (
                      <span className={`font-mono-num font-semibold ${ev.delta >= 0 ? "text-[var(--pass)]" : "text-[var(--fail)]"}`}>
                        {ev.delta > 0 ? `+${ev.delta}` : ev.delta}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {tab === "drive" && (
          <div className="space-y-6 text-xs">
            <div className="space-y-2">
              <h3 className="font-display text-xl font-medium">Bidirectional Google Drive Integration (<code className="font-mono-num text-sm">drive.file</code>)</h3>
              <p className="text-[var(--ink-muted)] max-w-2xl leading-relaxed">
                Uses your own Google OAuth Web Client ID (stored only in this browser — zero hardcoded secrets). Only two folders live on Drive: <code className="font-mono-num">chamuyo/</code> (source-of-truth snapshot, blind maintenance) and expendable <code className="font-mono-num">chamuyazos/</code> (<code className="font-mono-num">bus/</code> + <code className="font-mono-num">data/</code>). Delete <code className="font-mono-num">chamuyazos/</code> anytime and rebuild it straight from Amplify Postgres. Proprietary Google Docs and <code className="font-mono-num">.docx</code> files are strictly rejected.
              </p>
              <div className="flex flex-col sm:flex-row gap-2 max-w-xl">
                <input
                  type="text"
                  value={googleClientId}
                  onChange={(e) => setGoogleClientId(e.target.value)}
                  placeholder="Google OAuth Client ID (….apps.googleusercontent.com)"
                  className="flex-1 min-h-[38px] px-3 rounded border paper-rule bg-[var(--bg)] font-mono-num"
                />
                <button type="button" onClick={() => void handleConnectDrive()} className="min-h-[38px] px-4 rounded bg-[var(--ink)] text-[var(--surface)] font-medium cursor-pointer whitespace-nowrap">
                  {driveToken ? "Reconnect Drive" : "Connect Google Drive"}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <button
                type="button"
                disabled={!driveToken || busy}
                onClick={() => void handlePullDriveToDb()}
                className="border paper-rule rounded-lg p-4 text-left space-y-1 hover:border-[var(--accent)] cursor-pointer disabled:opacity-50"
              >
                <div className="font-semibold text-[var(--ink)]">1. Pull Drive → Amplify DB</div>
                <p className="text-[var(--ink-muted)]">Back up plain-text runs, interactions &amp; refined phases from Drive into Postgres.</p>
              </button>
              <button
                type="button"
                disabled={!driveToken || busy}
                onClick={() => void handlePushPhaseAndExperiment()}
                className="border paper-rule rounded-lg p-4 text-left space-y-1 hover:border-[var(--accent)] cursor-pointer disabled:opacity-50"
              >
                <div className="font-semibold text-[var(--ink)]">2. Push Phase &amp; Spec → Drive</div>
                <p className="text-[var(--ink-muted)]">Write refined phase markdown and latest Bedrock Ergo experiment spec to Drive.</p>
              </button>
              <button
                type="button"
                disabled={!driveToken || busy}
                onClick={() => void handleRestoreDriveFromDb()}
                className="border border-[var(--pass)]/50 rounded-lg p-4 text-left space-y-1 hover:border-[var(--pass)] cursor-pointer disabled:opacity-50"
              >
                <div className="font-semibold text-[var(--pass)]">3. Restore Drive from Amplify DB</div>
                <p className="text-[var(--ink-muted)]">Disaster recovery: rebuild expendable <code className="font-mono-num">chamuyazos/</code> if Google Drive files were deleted.</p>
              </button>
            </div>

            <div className="border paper-rule rounded-lg p-4 space-y-2.5">
              <div className="font-mono-num text-[11px] uppercase text-[var(--ink-faint)]">Draft Refined Phase for Drive Push &amp; DB Commit</div>
              <input type="text" value={newPhaseName} onChange={(e) => setNewPhaseName(e.target.value)} className="w-full sm:w-80 min-h-[36px] px-3 rounded border paper-rule bg-[var(--bg)] font-mono-num" />
              <textarea rows={3} value={newPhaseBody} onChange={(e) => setNewPhaseBody(e.target.value)} className="w-full p-3 rounded border paper-rule bg-[var(--bg)] font-mono-num" />
            </div>

            {syncLogs.length > 0 && (
              <div className="space-y-1.5">
                <div className="font-mono-num text-[11px] uppercase text-[var(--ink-faint)]">Recent Sync Audit Log</div>
                <ul className="divide-y divide-[var(--border-soft)] font-mono-num text-[11px]">
                  {syncLogs.slice(0, 10).map((sl, i) => (
                    <li key={sl.id ?? i} className="py-2 flex justify-between gap-2">
                      <span>{sl.direction} · {sl.items_count} item(s)</span>
                      <span className="text-[var(--ink-faint)]">{sl.status}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {tab === "sync" && (
          <div className="space-y-4 text-xs">
            <h3 className="font-display text-xl font-medium">Download Sync for Thin <code className="font-mono-num text-sm">chamuyo/</code> Execution</h3>
            <p className="text-[var(--ink-muted)] max-w-2xl leading-relaxed">
              Chamuyador keeps the deep multi-year archive inside the free Amplify Postgres database. Local <code className="font-mono-num">chamuyo/</code> stays lean by downloading only the latest verified HEAD (skills, silent phases, shared contracts, all 12 prompt kits, rubrics, taste matrices, scripts &amp; reference libraries).
            </p>
            <button
              type="button"
              onClick={() => void handleDownloadChamuyoSync()}
              className="min-h-[40px] px-4 rounded-lg bg-[var(--ink)] text-[var(--surface)] font-medium cursor-pointer inline-flex items-center gap-2"
            >
              <Download className="w-4 h-4" /> Download chamuyo-sync-head.json
            </button>
            <pre className="p-4 rounded-lg bg-[var(--bg)] border paper-rule font-mono-num overflow-x-auto whitespace-pre-wrap">
{`# Apply downloaded sync bundle cleanly onto a local thin chamuyo execution folder:
cd chamuyador/runner
.venv/bin/python -m chamuyador.cli apply-sync-head ~/Downloads/chamuyo-sync-head-*.json --target ../../chamuyo-sync`}
            </pre>
          </div>
        )}
      </section>
    </div>
  );
}
