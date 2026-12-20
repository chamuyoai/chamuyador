-- Chamuyador Amplify Gen 3 Postgres — Clean Greenfield Schema (v2)
-- Nuked legacy stacked migrations; single authoritative schema with strict per-user RLS.
-- Covers:
--   1. chamuyo_instances         (registered Chamuyo thin execution instances)
--   2. skill_versions            (immutable Git-like history of skills, phases, contracts, rubrics, kits)
--   3. experiments               (single-agent Amazon Bedrock Ergo 1.0 experiment registry)
--   4. run_events                (longitudinal archive of runs, failures, negative memory, sota_compare)
--   5. drive_sync_log            (Google Drive sync & disaster-recovery audit log)
--   6. user_opinions             (user ideas, opinions, suggestions, phase-change requests)
--   7. lab_events                (model-shift & milestone highlights)
--   8. model_baselines           (per-model/per-stack baselines: Gemini, Muse Spark, Claude, etc.)
--   9. historical_runs           (full-fidelity record_keeper.v1.3 + Possibility Factory runs)
--  10. run_assets                (stored media pointers, split parts, deep-text baselines, JSON artifacts)
--  11. phase_usage_opportunities (Usage x Divergence hot-phase opportunity radar)

-- 1. Registered Chamuyo thin execution instances
create table public.chamuyo_instances (
  id                   bigint generated always as identity primary key,
  owner_id             text not null default auth.uid() references auth."user"(id) on delete cascade,
  instance_key         text not null,
  display_name         text not null,
  host_label           text not null default 'local',
  last_synced_version  text not null default '6.1.0',
  last_head_sha        text,
  last_drive_sync_at   timestamptz,
  metadata             jsonb not null default '{}'::jsonb,
  created_at           timestamptz not null default now(),
  updated_at           timestamptz not null default now(),
  unique (owner_id, instance_key)
);
create index chamuyo_instances_owner_idx on public.chamuyo_instances (owner_id);
alter table public.chamuyo_instances enable row level security;
create policy "instances_select_own" on public.chamuyo_instances for select to authenticated using ((select auth.uid()) = owner_id);
create policy "instances_insert_own" on public.chamuyo_instances for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "instances_update_own" on public.chamuyo_instances for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "instances_delete_own" on public.chamuyo_instances for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.chamuyo_instances to authenticated;

-- 2. Immutable Git-like version history for skills, phases, contracts, kits, rubrics & snapshots
create table public.skill_versions (
  id                 bigint generated always as identity primary key,
  owner_id           text not null default auth.uid() references auth."user"(id) on delete cascade,
  repo_path          text not null,
  commit_sha         text not null,
  parent_sha         text,
  restored_from_sha  text,
  version_tag        text not null,
  kind               text not null check (kind in ('skill', 'phase', 'contract', 'kit', 'reference', 'rubric', 'matrix', 'script', 'fleet', 'pack_snapshot')),
  content            text not null,
  content_sha256     text not null,
  author_agent       text not null default 'user',
  commit_message     text not null,
  provenance         text not null default 'user',
  source             text not null default 'local' check (source in ('local', 'drive', 'bedrock-ergo', 'amplify-db')),
  created_at         timestamptz not null default now(),
  unique (owner_id, commit_sha)
);
create index skill_versions_owner_path_idx on public.skill_versions (owner_id, repo_path, created_at desc);
alter table public.skill_versions enable row level security;
create policy "versions_select_own" on public.skill_versions for select to authenticated using ((select auth.uid()) = owner_id);
create policy "versions_insert_own" on public.skill_versions for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "versions_delete_own" on public.skill_versions for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, delete on public.skill_versions to authenticated;

-- 3. Single-agent Amazon Bedrock Ergo 1.0 experiment registry
create table public.experiments (
  id                 bigint generated always as identity primary key,
  owner_id           text not null default auth.uid() references auth."user"(id) on delete cascade,
  experiment_id      text not null,
  spec_sha256        text not null,
  result_sha256      text,
  skill              text not null,
  model_id           text not null default 'us.amazon.ergo-1.0',
  region             text not null default 'us-east-1',
  target_runtime     text not null default 'bedrock-ergo-us-east-1',
  search_strategy    text not null default 'tpe',
  objective_mode     text not null default 'pareto',
  status             text not null default 'pending' check (status in ('pending', 'running', 'verified', 'blocked', 'rolled_back')),
  provenance         text not null default 'detached-spec',
  seven_gate_status  text,
  spec_json          jsonb not null,
  result_json        jsonb,
  created_at         timestamptz not null default now(),
  completed_at       timestamptz,
  unique (owner_id, experiment_id)
);
create index experiments_owner_created_idx on public.experiments (owner_id, created_at desc);
alter table public.experiments enable row level security;
create policy "experiments_select_own" on public.experiments for select to authenticated using ((select auth.uid()) = owner_id);
create policy "experiments_insert_own" on public.experiments for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "experiments_update_own" on public.experiments for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "experiments_delete_own" on public.experiments for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.experiments to authenticated;

-- 4. Longitudinal archive of runs, failures, negative-memory traps, and SOTA comparisons
create table public.run_events (
  id            bigint generated always as identity primary key,
  owner_id      text not null default auth.uid() references auth."user"(id) on delete cascade,
  event_key     text not null,
  event_kind    text not null check (event_kind in ('run', 'failure', 'negative_memory', 'interaction', 'reflection', 'drift', 'decay', 'sota_compare')),
  skill         text not null,
  phase_id      text,
  signal        text,
  delta         double precision,
  summary       text not null,
  source        text not null default 'drive' check (source in ('drive', 'local', 'bedrock-ergo', 'strands-bedrock-ergo', 'user', 'ratchet')),
  payload       jsonb not null default '{}'::jsonb,
  occurred_at   timestamptz not null default now(),
  unique (owner_id, event_key)
);
create index run_events_owner_time_idx on public.run_events (owner_id, occurred_at desc);
create index run_events_owner_skill_idx on public.run_events (owner_id, skill);
alter table public.run_events enable row level security;
create policy "events_select_own" on public.run_events for select to authenticated using ((select auth.uid()) = owner_id);
create policy "events_insert_own" on public.run_events for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "events_delete_own" on public.run_events for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, delete on public.run_events to authenticated;

-- 5. Bidirectional Google Drive sync & disaster-recovery log
create table public.drive_sync_log (
  id               bigint generated always as identity primary key,
  owner_id         text not null default auth.uid() references auth."user"(id) on delete cascade,
  direction        text not null check (direction in ('pull_from_drive', 'push_to_drive', 'restore_drive_from_vault', 'download_for_chamuyo')),
  drive_folder_id  text,
  items_count      integer not null default 0,
  status           text not null default 'ok',
  detail           jsonb not null default '{}'::jsonb,
  synced_at        timestamptz not null default now()
);
create index drive_sync_owner_idx on public.drive_sync_log (owner_id, synced_at desc);
alter table public.drive_sync_log enable row level security;
create policy "sync_select_own" on public.drive_sync_log for select to authenticated using ((select auth.uid()) = owner_id);
create policy "sync_insert_own" on public.drive_sync_log for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "sync_delete_own" on public.drive_sync_log for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, delete on public.drive_sync_log to authenticated;

-- 6. User-submitted ideas, opinions, suggestions, and phase-change requests
create table public.user_opinions (
  id          bigint generated always as identity primary key,
  owner_id    text not null default auth.uid() references auth."user"(id) on delete cascade,
  skill       text not null default 'chamuyo',
  kind        text not null default 'idea' check (kind in ('idea', 'opinion', 'suggestion', 'phase-change')),
  body        text not null,
  resolved    boolean not null default false,
  created_at  timestamptz not null default now()
);
create index user_opinions_owner_idx on public.user_opinions (owner_id, created_at desc);
alter table public.user_opinions enable row level security;
create policy "opinions_select_own" on public.user_opinions for select to authenticated using ((select auth.uid()) = owner_id);
create policy "opinions_insert_own" on public.user_opinions for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "opinions_update_own" on public.user_opinions for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "opinions_delete_own" on public.user_opinions for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.user_opinions to authenticated;

-- 7. Experimenter milestone & model-shift event highlights
create table public.lab_events (
  id          bigint generated always as identity primary key,
  owner_id    text not null default auth.uid() references auth."user"(id) on delete cascade,
  event_date  date not null default current_date,
  kind        text not null default 'milestone' check (kind in ('model-shift', 'infra', 'catalog', 'milestone')),
  title       text not null,
  detail      text not null default '',
  created_at  timestamptz not null default now()
);
create index lab_events_owner_idx on public.lab_events (owner_id, event_date desc, created_at desc);
alter table public.lab_events enable row level security;
create policy "lab_events_select_own" on public.lab_events for select to authenticated using ((select auth.uid()) = owner_id);
create policy "lab_events_insert_own" on public.lab_events for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "lab_events_update_own" on public.lab_events for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "lab_events_delete_own" on public.lab_events for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.lab_events to authenticated;

-- 8. Per-model / per-stack baselines (`chamuyazos.baseline.v1`)
create table public.model_baselines (
  id                     bigint generated always as identity primary key,
  owner_id               text not null default auth.uid() references auth."user"(id) on delete cascade,
  baseline_id            text not null,
  stack_key              text not null,
  client                 text not null default 'unknown',
  core_model             text not null default 'unknown',
  chamuyo_version        text not null default '9.5.1',
  modalities_json        jsonb not null default '{}'::jsonb,
  environment_json       jsonb not null default '{}'::jsonb,
  skills_runtime_json    jsonb not null default '{}'::jsonb,
  probes_json            jsonb not null default '[]'::jsonb,
  variant_gate_json      jsonb not null default '{}'::jsonb,
  has_deep_text_baseline boolean not null default false,
  drive_folder_id        text,
  content_sha256         text not null,
  created_at             timestamptz not null default now(),
  updated_at             timestamptz not null default now(),
  unique (owner_id, baseline_id)
);
create index model_baselines_owner_stack_idx on public.model_baselines (owner_id, stack_key, updated_at desc);
alter table public.model_baselines enable row level security;
create policy "baselines_select_own" on public.model_baselines for select to authenticated using ((select auth.uid()) = owner_id);
create policy "baselines_insert_own" on public.model_baselines for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "baselines_update_own" on public.model_baselines for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "baselines_delete_own" on public.model_baselines for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.model_baselines to authenticated;

-- 9. Full-fidelity historical runs (`record_keeper.v1.3` + Possibility Factory runs)
create table public.historical_runs (
  id                   bigint generated always as identity primary key,
  owner_id             text not null default auth.uid() references auth."user"(id) on delete cascade,
  run_id               text not null,
  slug                 text not null,
  stack_key            text not null default 'unknown',
  run_date             text not null,
  skill_version_start  text not null default 'unknown',
  skill_version_end    text not null default 'unknown',
  objective            text not null default '',
  insights_json        jsonb not null default '[]'::jsonb,
  rubric_hooks_json    jsonb not null default '{}'::jsonb,
  phases_json          jsonb not null default '[]'::jsonb,
  attempts_json        jsonb not null default '[]'::jsonb,
  transcript_md        text not null default '',
  source               text not null default 'drive-record-keeper',
  drive_folder_id      text,
  content_sha256       text not null,
  recorded_at          timestamptz not null default now(),
  unique (owner_id, run_id)
);
create index historical_runs_owner_time_idx on public.historical_runs (owner_id, recorded_at desc);
create index historical_runs_owner_stack_idx on public.historical_runs (owner_id, stack_key);
alter table public.historical_runs enable row level security;
create policy "historical_runs_select_own" on public.historical_runs for select to authenticated using ((select auth.uid()) = owner_id);
create policy "historical_runs_insert_own" on public.historical_runs for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "historical_runs_update_own" on public.historical_runs for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "historical_runs_delete_own" on public.historical_runs for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.historical_runs to authenticated;

-- 10. Stored run & baseline assets (media pointers, split parts, deep-text baselines, JSON artifacts)
create table public.run_assets (
  id               bigint generated always as identity primary key,
  owner_id         text not null default auth.uid() references auth."user"(id) on delete cascade,
  asset_key        text not null,
  parent_kind      text not null check (parent_kind in ('run', 'baseline')),
  parent_id        text not null,
  filename         text not null,
  mime_type        text not null default 'application/octet-stream',
  byte_size        bigint not null default 0,
  sha256           text,
  drive_file_id    text,
  split_parts_json jsonb not null default '[]'::jsonb,
  inline_text      text,
  metadata_json    jsonb not null default '{}'::jsonb,
  backed_up_at     timestamptz not null default now(),
  unique (owner_id, asset_key)
);
create index run_assets_owner_parent_idx on public.run_assets (owner_id, parent_kind, parent_id);
alter table public.run_assets enable row level security;
create policy "run_assets_select_own" on public.run_assets for select to authenticated using ((select auth.uid()) = owner_id);
create policy "run_assets_insert_own" on public.run_assets for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "run_assets_update_own" on public.run_assets for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "run_assets_delete_own" on public.run_assets for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.run_assets to authenticated;

-- 11. Usage x Divergence hot-phase opportunity radar
create table public.phase_usage_opportunities (
  id                   bigint generated always as identity primary key,
  owner_id             text not null default auth.uid() references auth."user"(id) on delete cascade,
  opportunity_key      text not null,
  phase_id             text not null,
  primitive            text not null default 'P2',
  usage_count          integer not null default 0,
  used_by_skills_json  jsonb not null default '[]'::jsonb,
  divergent_axes_json  jsonb not null default '[]'::jsonb,
  gate_status          text not null check (gate_status in ('hot_shared', 'variant_ready', 'watch_divergence', 'defer_low_usage')),
  recommendation       text not null default '',
  updated_at           timestamptz not null default now(),
  unique (owner_id, opportunity_key)
);
create index phase_usage_opps_owner_status_idx on public.phase_usage_opportunities (owner_id, gate_status, usage_count desc);
alter table public.phase_usage_opportunities enable row level security;
create policy "phase_opps_select_own" on public.phase_usage_opportunities for select to authenticated using ((select auth.uid()) = owner_id);
create policy "phase_opps_insert_own" on public.phase_usage_opportunities for insert to authenticated with check ((select auth.uid()) = owner_id);
create policy "phase_opps_update_own" on public.phase_usage_opportunities for update to authenticated using ((select auth.uid()) = owner_id) with check ((select auth.uid()) = owner_id);
create policy "phase_opps_delete_own" on public.phase_usage_opportunities for delete to authenticated using ((select auth.uid()) = owner_id);
grant select, insert, update, delete on public.phase_usage_opportunities to authenticated;
