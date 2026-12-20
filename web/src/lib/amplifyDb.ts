import { createClient } from "@aws-amplifygen3/backend-client-js";
import { sha256Hex } from "./detached";
import type { DetachedResultBundle, DetachedSpec, Snapshot } from "./types";

export interface DbVersionRow {
  id?: number;
  repo_path: string;
  commit_sha: string;
  parent_sha: string | null;
  restored_from_sha: string | null;
  version_tag: string;
  kind: "skill" | "phase" | "contract" | "kit" | "reference" | "rubric" | "matrix" | "script" | "fleet" | "pack_snapshot";
  content: string;
  content_sha256: string;
  author_agent: string;
  commit_message: string;
  provenance: string;
  source: "local" | "drive" | "bedrock-ergo" | "amplify-db";
  created_at?: string;
}

export interface DbExperimentRow {
  id?: number;
  experiment_id: string;
  spec_sha256: string;
  result_sha256: string | null;
  skill: string;
  model_id: string;
  region: string;
  target_runtime: string;
  search_strategy: string;
  objective_mode: string;
  status: "pending" | "running" | "verified" | "blocked" | "rolled_back";
  provenance: string;
  seven_gate_status: string | null;
  spec_json: DetachedSpec;
  result_json: DetachedResultBundle | null;
  created_at?: string;
  completed_at?: string | null;
}

export interface DbEventRow {
  id?: number;
  event_key: string;
  event_kind: "run" | "failure" | "negative_memory" | "interaction" | "reflection" | "drift" | "decay";
  skill: string;
  phase_id: string | null;
  signal: string | null;
  delta: number | null;
  summary: string;
  source: "drive" | "local" | "bedrock-ergo" | "user" | "ratchet";
  payload: Record<string, unknown>;
  occurred_at?: string;
}

export interface DbSyncLogRow {
  id?: number;
  direction: "pull_from_drive" | "push_to_drive" | "restore_drive_from_vault" | "download_for_chamuyo";
  drive_folder_id: string | null;
  items_count: number;
  status: string;
  detail: Record<string, unknown>;
  synced_at?: string;
}

export interface DbInstanceRow {
  id?: number;
  instance_key: string;
  display_name: string;
  host_label: string;
  last_synced_version: string;
  last_head_sha: string | null;
  last_drive_sync_at: string | null;
  metadata: Record<string, unknown>;
  updated_at?: string;
}

export interface DbModelBaselineRow {
  id?: number;
  baseline_id: string;
  stack_key: string;
  client: string;
  core_model: string;
  chamuyo_version: string;
  modalities_json: Record<string, unknown>;
  environment_json: Record<string, unknown>;
  skills_runtime_json: Record<string, unknown>;
  probes_json: Record<string, unknown>[];
  variant_gate_json: Record<string, unknown>;
  has_deep_text_baseline: boolean;
  drive_folder_id?: string | null;
  content_sha256: string;
  created_at?: string;
  updated_at?: string;
}

export interface DbHistoricalRunRow {
  id?: number;
  run_id: string;
  slug: string;
  stack_key: string;
  run_date: string;
  skill_version_start: string;
  skill_version_end: string;
  objective: string;
  insights_json: unknown[];
  rubric_hooks_json: Record<string, unknown>;
  phases_json: unknown[];
  attempts_json: unknown[];
  transcript_md: string;
  source: string;
  drive_folder_id?: string | null;
  content_sha256: string;
  recorded_at?: string;
}

export interface DbRunAssetRow {
  id?: number;
  asset_key: string;
  parent_kind: "run" | "baseline";
  parent_id: string;
  filename: string;
  mime_type: string;
  byte_size: number;
  sha256?: string | null;
  drive_file_id?: string | null;
  split_parts_json: unknown[];
  inline_text?: string | null;
  metadata_json: Record<string, unknown>;
  backed_up_at?: string;
}

export interface DbPhaseOpportunityRow {
  id?: number;
  opportunity_key: string;
  phase_id: string;
  primitive: string;
  usage_count: number;
  used_by_skills_json: string[];
  divergent_axes_json: string[];
  gate_status: "hot_shared" | "variant_ready" | "watch_divergence" | "defer_low_usage";
  recommendation: string;
  updated_at?: string;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
let cachedClient: ReturnType<typeof createClient<any>> | null = null;

export function getAmplifyDbConfig(): { url: string; key: string; configured: boolean } {
  const url = (import.meta.env.AMPLIFY_BACKEND_URL ?? "").trim();
  const key = (import.meta.env.AMPLIFY_BACKEND_PUBLISHABLE_KEY ?? "").trim();
  return { url, key, configured: Boolean(url && key) };
}

export function amplifyDb() {
  const cfg = getAmplifyDbConfig();
  if (!cfg.configured) return null;
  if (!cachedClient) {
    cachedClient = createClient(cfg.url, cfg.key);
  }
  return cachedClient;
}

export async function getCurrentAccessToken(): Promise<string | null> {
  const client = amplifyDb();
  if (!client) return null;
  const { data } = await client.auth.getSession();
  return data?.session?.access_token ?? null;
}

async function currentUserId(): Promise<string | null> {
  const client = amplifyDb();
  if (!client) return null;
  const { data } = await client.auth.getSession();
  return data?.session?.user?.id ?? null;
}

export async function makeCommitSha(
  repoPath: string,
  content: string,
  parentSha: string | null
): Promise<{ commit_sha: string; content_sha256: string }> {
  const contentHash = await sha256Hex(content);
  const commitHash = await sha256Hex(`${repoPath}|${parentSha ?? "ROOT"}|${contentHash}|${Date.now()}`);
  return { commit_sha: commitHash.slice(0, 16), content_sha256: contentHash };
}

/**
 * Snapshot ALL Chamuyo assets (core, 12 skills, 31 silent phases, 7 contracts, 12 kits,
 * reference craft cards, scripts, rubrics, taste matrices, casebook & negative memory)
 * directly into the free built-in Amplify Gen 3 Postgres database.
 */
export async function seedAmplifyDbFromSnapshot(snapshot: Snapshot): Promise<{ inserted: number; error: string | null }> {
  const client = amplifyDb();
  const uid = await currentUserId();
  if (!client || !uid) return { inserted: 0, error: "Sign in to Amplify DB first." };

  let inserted = 0;

  await client.from("chamuyo_instances").upsert(
    {
      owner_id: uid,
      instance_key: "chamuyo-primary",
      display_name: "Chamuyo Core Pack",
      host_label: "local-or-drive",
      last_synced_version: snapshot.version,
      metadata: {
        skills_count: snapshot.catalog.skills.length,
        phases_count: snapshot.catalog.phases.length,
        contracts_count: snapshot.catalog.contracts.length,
      },
      updated_at: new Date().toISOString(),
    },
    { onConflict: "owner_id,instance_key" }
  );

  const items: { path: string; kind: DbVersionRow["kind"]; content: string; msg: string }[] = [
    { path: "chamuyo/SKILL.md", kind: "contract", content: snapshot.catalog.core.skill_md, msg: `Baseline chamuyo core v${snapshot.version}` },
    ...snapshot.catalog.contracts
      .filter((c) => c.content)
      .map((c) => ({
        path: c.repo_path ?? `chamuyo/shared/${c.name}`,
        kind: "contract" as const,
        content: c.content as string,
        msg: `Shared contract ${c.name}`,
      })),
    ...snapshot.catalog.phases.map((p) => ({
      path: `chamuyo/shared/phases/${p.id}.md`,
      kind: "phase" as const,
      content: p.body,
      msg: `Silent phase ${p.id} (${p.primitive})`,
    })),
  ];

  for (const s of snapshot.catalog.skills) {
    items.push({
      path: `chamuyo/skills/${s.name}/SKILL.md`,
      kind: "skill",
      content: s.skill_md,
      msg: `Skill ${s.name} v${s.version}`,
    });
    items.push({
      path: `chamuyo/skills/${s.name}/taste-matrix.json`,
      kind: "matrix",
      content: JSON.stringify({ skill: s.name, version: s.version, category: s.category, knobs: s.knobs }, null, 2) + "\n",
      msg: `Taste matrix ${s.name} v${s.version}`,
    });
    if (s.rubric_md) {
      items.push({
        path: `chamuyo/shared/rubrics/${s.name}.md`,
        kind: "rubric",
        content: s.rubric_md,
        msg: `Rubric card ${s.name}`,
      });
    }
    for (const k of s.kits) {
      items.push({
        path: k.repo_path ?? `chamuyo/skills/${s.name}/kits/${k.name}`,
        kind: "kit",
        content: k.content,
        msg: `Prompt kit ${k.name}`,
      });
    }
    for (const r of s.refs) {
      if (r.content) {
        items.push({
          path: r.repo_path ?? `chamuyo/skills/${s.name}/${r.path}`,
          kind: r.kind === "script" ? "script" : "reference",
          content: r.content,
          msg: `Reference asset ${r.path}`,
        });
      }
    }
  }

  for (const item of items) {
    const contentHash = await sha256Hex(item.content);
    const deterministicCommit = (await sha256Hex(`${item.path}|${snapshot.version}|${contentHash}`)).slice(0, 16);
    const { error } = await client.from("skill_versions").upsert(
      {
        owner_id: uid,
        repo_path: item.path,
        commit_sha: deterministicCommit,
        parent_sha: null,
        restored_from_sha: null,
        version_tag: snapshot.version,
        kind: item.kind,
        content: item.content,
        content_sha256: contentHash,
        author_agent: "steward",
        commit_message: item.msg,
        provenance: "amplify-db-seed",
        source: "amplify-db",
      },
      { onConflict: "owner_id,commit_sha" }
    );
    if (!error) inserted += 1;
  }

  for (const cb of snapshot.casebook) {
    await client.from("run_events").upsert(
      {
        owner_id: uid,
        event_key: `casebook-${cb.id}`,
        event_kind: cb.shelf === "failure" ? "failure" : "run",
        skill: cb.skill,
        phase_id: cb.phase,
        signal: null,
        delta: cb.delta,
        summary: cb.title,
        source: cb.source === "ratchet" ? "ratchet" : cb.source === "user" ? "user" : "local",
        payload: { tag: cb.tag, shelf: cb.shelf },
      },
      { onConflict: "owner_id,event_key" }
    );
  }
  for (const nm of snapshot.ratchet.negative_memory) {
    await client.from("run_events").upsert(
      {
        owner_id: uid,
        event_key: `ratchet-nm-${nm.id}`,
        event_kind: "negative_memory",
        skill: "comic-pages",
        phase_id: `G${nm.after_gen}`,
        signal: "regen",
        delta: nm.delta,
        summary: `${nm.rule}: ${nm.reason}`,
        source: "ratchet",
        payload: nm,
      },
      { onConflict: "owner_id,event_key" }
    );
  }
  for (const sn of snapshot.internal_fleet.self_negative_memory) {
    await client.from("run_events").upsert(
      {
        owner_id: uid,
        event_key: `self-nm-${sn.id}`,
        event_kind: "negative_memory",
        skill: "chamuyador-self",
        phase_id: "steward",
        signal: null,
        delta: sn.delta ?? null,
        summary: `${sn.rule}: ${sn.reason}`,
        source: "bedrock-ergo",
        payload: sn,
      },
      { onConflict: "owner_id,event_key" }
    );
  }

  const sp = snapshot.sample_detached_spec;
  await client.from("experiments").upsert(
    {
      owner_id: uid,
      experiment_id: sp.experiment_id,
      spec_sha256: sp.spec_sha256,
      skill: sp.skill,
      model_id: sp.model_policy?.model_id ?? "us.amazon.ergo-1.0",
      region: sp.model_policy?.region ?? "us-east-1",
      target_runtime: sp.target_runtime,
      search_strategy: sp.optimizer.search_strategy,
      objective_mode: sp.optimizer.objective_mode,
      status: "pending",
      provenance: "amplify-db-seed",
      spec_json: sp,
    },
    { onConflict: "owner_id,experiment_id" }
  );

  // Also back up all per-model baselines, rich historical runs, stored assets, and Usage x Divergence opportunities!
  const backupBundle = snapshot.baseline_radar?.amplify_db_backup_bundle;
  if (backupBundle) {
    const backed = await backupBaselinesAndRunsToAmplifyDb(backupBundle);
    inserted += backed.inserted;
  }

  return { inserted, error: null };
}

/**
 * Losslessly back up all per-model baselines (`chamuyazos.baseline.v1`), full-fidelity historical runs
 * (`record_keeper.v1.3` + Possibility Factory runs), stored run/baseline assets, and Usage x Divergence
 * hot-phase opportunities into the Amplify Gen 3 Postgres database.
 */
export async function backupBaselinesAndRunsToAmplifyDb(
  bundle: {
    model_baselines?: Record<string, unknown>[];
    historical_runs?: Record<string, unknown>[];
    run_assets?: Record<string, unknown>[];
    phase_usage_opportunities?: Record<string, unknown>[];
  }
): Promise<{ inserted: number; error: string | null }> {
  const client = amplifyDb();
  const uid = await currentUserId();
  if (!client || !uid) return { inserted: 0, error: "Sign in to Amplify DB first." };

  let inserted = 0;

  for (const b of bundle.model_baselines ?? []) {
    const { error } = await client.from("model_baselines").upsert(
      {
        owner_id: uid,
        baseline_id: String(b.baseline_id ?? "baseline-unknown"),
        stack_key: String(b.stack_key ?? "unknown"),
        client: String(b.client ?? "unknown"),
        core_model: String(b.core_model ?? "unknown"),
        chamuyo_version: String(b.chamuyo_version ?? "9.5.1"),
        modalities_json: (b.modalities_detail ?? b.modalities ?? {}) as Record<string, unknown>,
        environment_json: (b.environment ?? {}) as Record<string, unknown>,
        skills_runtime_json: (b.skills_runtime ?? {}) as Record<string, unknown>,
        probes_json: (b.probes ?? []) as Record<string, unknown>[],
        variant_gate_json: (b.variant_gate_evaluation ?? {}) as Record<string, unknown>,
        has_deep_text_baseline: Boolean(b.has_deep_text_baseline),
        content_sha256: String(b.content_sha256 ?? "unknown"),
        updated_at: new Date().toISOString(),
      },
      { onConflict: "owner_id,baseline_id" }
    );
    if (!error) inserted += 1;
  }

  for (const r of bundle.historical_runs ?? []) {
    const { error } = await client.from("historical_runs").upsert(
      {
        owner_id: uid,
        run_id: String(r.run_id ?? "run-unknown"),
        slug: String(r.slug ?? "run"),
        stack_key: String(r.stack_key ?? "unknown"),
        run_date: String(r.run_date ?? "2026-12-20"),
        skill_version_start: String(r.skill_version_start ?? "unknown"),
        skill_version_end: String(r.skill_version_end ?? "unknown"),
        objective: String(r.objective ?? ""),
        insights_json: (r.insights ?? []) as unknown[],
        rubric_hooks_json: (r.rubric_hooks ?? {}) as Record<string, unknown>,
        phases_json: (r.phases ?? []) as unknown[],
        attempts_json: (r.attempts ?? []) as unknown[],
        transcript_md: String(r.transcript_md ?? ""),
        source: String(r.source ?? "drive-record-keeper"),
        content_sha256: String(r.content_sha256 ?? "unknown"),
      },
      { onConflict: "owner_id,run_id" }
    );
    if (!error) inserted += 1;
  }

  for (const a of bundle.run_assets ?? []) {
    const { error } = await client.from("run_assets").upsert(
      {
        owner_id: uid,
        asset_key: String(a.asset_key ?? "asset-unknown"),
        parent_kind: a.parent_kind === "baseline" ? "baseline" : "run",
        parent_id: String(a.parent_id ?? "unknown"),
        filename: String(a.filename ?? "unknown"),
        mime_type: String(a.mime_type ?? "application/octet-stream"),
        byte_size: Number(a.byte_size ?? 0),
        sha256: a.sha256 ? String(a.sha256) : null,
        drive_file_id: a.drive_file_id ? String(a.drive_file_id) : null,
        split_parts_json: (a.split_parts ?? []) as unknown[],
        inline_text: a.inline_text ? String(a.inline_text) : null,
        metadata_json: (a.metadata ?? {}) as Record<string, unknown>,
        backed_up_at: new Date().toISOString(),
      },
      { onConflict: "owner_id,asset_key" }
    );
    if (!error) inserted += 1;
  }

  for (const o of bundle.phase_usage_opportunities ?? []) {
    const { error } = await client.from("phase_usage_opportunities").upsert(
      {
        owner_id: uid,
        opportunity_key: String(o.opportunity_key ?? `phase::${o.phase_id}`),
        phase_id: String(o.phase_id ?? "unknown"),
        primitive: String(o.primitive ?? "P2"),
        usage_count: Number(o.usage_count ?? 0),
        used_by_skills_json: (o.used_by_skills ?? []) as string[],
        divergent_axes_json: (o.divergent_axes ?? []) as string[],
        gate_status: String(o.gate_status ?? "defer_low_usage"),
        recommendation: String(o.recommendation ?? ""),
        updated_at: new Date().toISOString(),
      },
      { onConflict: "owner_id,opportunity_key" }
    );
    if (!error) inserted += 1;
  }

  return { inserted, error: null };
}

export async function commitVersionToDb(
  params: Omit<DbVersionRow, "id" | "commit_sha" | "content_sha256" | "created_at">
): Promise<{ row: DbVersionRow | null; error: string | null }> {
  const client = amplifyDb();
  const uid = await currentUserId();
  if (!client || !uid) return { row: null, error: "Sign in to Amplify DB first." };
  const hashes = await makeCommitSha(params.repo_path, params.content, params.parent_sha);
  const { data, error } = await client
    .from("skill_versions")
    .insert({ owner_id: uid, ...params, ...hashes })
    .select()
    .single();
  if (error) return { row: null, error: error.message };
  return { row: data as DbVersionRow, error: null };
}

export async function persistDetachedExperiment(spec: DetachedSpec): Promise<void> {
  const client = amplifyDb();
  const uid = await currentUserId();
  if (!client || !uid) return;
  await client.from("experiments").upsert(
    {
      owner_id: uid,
      experiment_id: spec.experiment_id,
      spec_sha256: spec.spec_sha256,
      skill: spec.skill,
      model_id: spec.model_policy?.model_id ?? "us.amazon.ergo-1.0",
      region: spec.model_policy?.region ?? "us-east-1",
      target_runtime: spec.target_runtime,
      search_strategy: spec.optimizer.search_strategy,
      objective_mode: spec.optimizer.objective_mode,
      status: "pending",
      provenance: spec.origin_host,
      spec_json: spec,
    },
    { onConflict: "owner_id,experiment_id" }
  );
}

export async function persistDetachedResult(bundle: DetachedResultBundle): Promise<void> {
  const client = amplifyDb();
  const uid = await currentUserId();
  if (!client || !uid) return;
  const status = bundle.seven_gate?.status === "AUTO_PROMOTE" ? "verified" : "blocked";
  await client
    .from("experiments")
    .update({
      result_sha256: bundle.result_sha256 ?? null,
      status,
      provenance: bundle.provenance,
      seven_gate_status: bundle.seven_gate?.status ?? null,
      result_json: bundle,
      completed_at: bundle.completed_at,
    })
    .eq("experiment_id", bundle.experiment_id);
  await client.from("run_events").upsert(
    {
      owner_id: uid,
      event_key: `result-${bundle.experiment_id}`,
      event_kind: "run",
      skill: bundle.skill,
      phase_id: "steward",
      signal: null,
      delta: null,
      summary: `Ingested ${bundle.experiment_id} (${bundle.provenance}, gate=${bundle.seven_gate?.status ?? "unknown"})`,
      source: "bedrock-ergo",
      payload: { experiment_id: bundle.experiment_id, spec_sha256: bundle.spec_sha256 },
    },
    { onConflict: "owner_id,event_key" }
  );
}

export async function recordDriveSyncLog(row: Omit<DbSyncLogRow, "id" | "synced_at">): Promise<void> {
  const client = amplifyDb();
  const uid = await currentUserId();
  if (!client || !uid) return;
  await client.from("drive_sync_log").insert({ owner_id: uid, ...row });
}

export async function fetchAllAmplifyDbData(): Promise<{
  instances: DbInstanceRow[];
  versions: DbVersionRow[];
  experiments: DbExperimentRow[];
  events: DbEventRow[];
  syncLogs: DbSyncLogRow[];
  modelBaselines: DbModelBaselineRow[];
  historicalRuns: DbHistoricalRunRow[];
  runAssets: DbRunAssetRow[];
  phaseOpportunities: DbPhaseOpportunityRow[];
  error: string | null;
}> {
  const client = amplifyDb();
  if (!client) {
    return {
      instances: [],
      versions: [],
      experiments: [],
      events: [],
      syncLogs: [],
      modelBaselines: [],
      historicalRuns: [],
      runAssets: [],
      phaseOpportunities: [],
      error: "Backend not configured.",
    };
  }
  const [ins, ver, exp, evt, log, bas, hruns, assets, opps] = await Promise.all([
    client.from("chamuyo_instances").select("*").order("updated_at", { ascending: false }).limit(25),
    client.from("skill_versions").select("*").order("created_at", { ascending: false }).limit(400),
    client.from("experiments").select("*").order("created_at", { ascending: false }).limit(100),
    client.from("run_events").select("*").order("occurred_at", { ascending: false }).limit(400),
    client.from("drive_sync_log").select("*").order("synced_at", { ascending: false }).limit(50),
    client.from("model_baselines").select("*").order("updated_at", { ascending: false }).limit(50),
    client.from("historical_runs").select("*").order("recorded_at", { ascending: false }).limit(200),
    client.from("run_assets").select("*").order("backed_up_at", { ascending: false }).limit(400),
    client.from("phase_usage_opportunities").select("*").order("usage_count", { ascending: false }).limit(100),
  ]);
  const err = ins.error || ver.error || exp.error || evt.error || log.error;
  return {
    instances: (ins.data as DbInstanceRow[]) ?? [],
    versions: (ver.data as DbVersionRow[]) ?? [],
    experiments: (exp.data as DbExperimentRow[]) ?? [],
    events: (evt.data as DbEventRow[]) ?? [],
    syncLogs: (log.data as DbSyncLogRow[]) ?? [],
    modelBaselines: (bas.data as DbModelBaselineRow[]) ?? [],
    historicalRuns: (hruns.data as DbHistoricalRunRow[]) ?? [],
    runAssets: (assets.data as DbRunAssetRow[]) ?? [],
    phaseOpportunities: (opps.data as DbPhaseOpportunityRow[]) ?? [],
    error: err ? err.message : null,
  };
}
