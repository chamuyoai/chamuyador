export interface PhaseInfo {
  id: string;
  lineage: string;
  turn_mode: string;
  prevents: string;
  primitive: string;
  words: number;
  tokens: number;
  body: string;
  used_by: string[];
}

export interface KnobTrace {
  key: string;
  value: unknown;
  referenced: boolean;
}

export interface SkillKit {
  name: string;
  repo_path?: string;
  sha256?: string;
  content: string;
}

export interface SharedContract {
  name: string;
  repo_path?: string;
  sha256?: string;
  tokens: number;
  words: number;
  content?: string;
  used_by: string[];
}

export interface EvalCase {
  name: string;
  input: string;
  expected_output: string;
  metadata?: {
    skill?: string;
    category?: string;
    split?: string;
    pinned?: boolean;
    capacity?: string;
  };
}

export interface SkillEntry {
  name: string;
  version: string;
  category: "core" | "creative" | "craft" | "builder" | string;
  visibility?: "oss" | "non-oss";
  status: string;
  description: string;
  phases: string[];
  primitives: string[];
  shared_contracts: string[];
  knobs: Record<string, unknown>;
  knob_trace: KnobTrace[];
  dead_knobs: number;
  tokens: {
    skill: number;
    phases: number;
    kits: number;
    total: number;
  };
  eval_cases: EvalCase[];
  kits: SkillKit[];
  refs: { path: string; repo_path?: string; kind?: string; sha256?: string; tokens: number; content?: string }[];
  skill_md: string;
  rubric_md: string;
  ledger: string;
}

export interface StrandsRun {
  schema: string;
  provenance: string;
  sdk: {
    strands_agents: string;
    engine: string;
    search: string;
    objective?: string;
    selection: string;
    score_model: string;
    tunable_markers: string[];
    active_search_vars?: string[];
  };
  skill: string;
  objective_mode: string;
  seed: number;
  budget: { max_rollouts: number; max_iterations: number };
  improved: boolean;
  best_candidate_id: string;
  baseline_scores: Record<string, number>;
  best_scores: Record<string, number>;
  best_values: Record<string, string>;
  pareto_front_size: number;
  candidates_evaluated: number;
  candidates_sample: Record<string, string | number | boolean | null>[];
  summary: string;
  otel_span: {
    trace_id: string;
    span_name: string;
    attributes: Record<string, string>;
  };
}

export interface StoryboardFrame {
  tc: string;
  beat: string;
  prompt: string;
  audio: string;
  anchor: string;
  safe: string;
}

export interface RatchetGenre {
  id: string;
  title: string;
  duration_s: number;
  bpm: number;
  palette: string;
  lighting: string;
  hook: string;
  anchors: string[];
  forbidden: string[];
  gen0_frames: StoryboardFrame[];
  final_frames: StoryboardFrame[];
  gen0_scores: Record<string, number>;
  final_scores: Record<string, number>;
}

export interface RatchetProbe {
  id: string;
  after_gen: number;
  label: string;
  candidate_score: number;
  champion_score: number;
  delta: number;
  reason: string;
  rule: string;
}

export interface RatchetData {
  seed_idea: string;
  monotonic_verified: boolean;
  gen0_score: number;
  champion_score: number;
  lift: number;
  total_frames: number;
  generations: { gen: number; label: string; change: string; score: number; worst_genre: number; tier1: number }[];
  rejected_probes: RatchetProbe[];
  negative_memory: { id: string; rule: string; delta: number; reason: string; after_gen: number }[];
  benchmarks: RatchetGenre[];
}

export interface ValidationProfile {
  id: string;
  label: string;
  pass_threshold: number;
  penalty_mult: number;
  note: string;
  diagnostics: {
    min: number;
    max: number;
    mean: number;
    spread: number;
    std_dev: number;
    ceiling_saturation_pct: number;
    discrimination_index: number;
    pass_count: number;
    total: number;
  };
  scores: { skill: string; score: number }[];
}

export interface MemoryItem {
  id: string;
  skill?: string;
  text: string;
  confidence: number;
  ttl_days: number;
  last_reinforced_at: string;
  contra: number;
  tag?: string;
  age_days: number;
  effective_confidence: number;
  eviction_reason?: string;
}

export interface DriftAssessment {
  phase_id: string;
  skill: string;
  status: "PRUNE_ABSORBED" | "WATCH_SHRINKING" | "KEEP_ACTIVE" | "INSUFFICIENT_DATA";
  a0_then: number;
  a0_now: number;
  a0_gain: number;
  lift_then: number;
  lift_now: number;
  tokens_saved_if_pruned: number;
  latest_model: string;
}

export interface ModelPolicy {
  provider: "amazon-bedrock";
  family: string;
  architecture: string;
  context_window: number;
  max_output_tokens: number;
  model_id: "us.amazon.ergo-1.0" | "global.amazon.ergo-1.0" | string;
  allowed_profiles: string[];
  region: string;
}

export interface DetachedSpec {
  schema: "chamuyador.detached_experiment.v1";
  experiment_id: string;
  created_at: string;
  origin_host: string;
  target_runtime: string;
  model_policy?: ModelPolicy;
  skill: string;
  optimizer: {
    engine: string;
    search_strategy: "tpe" | "thompson";
    objective_mode: "weighted" | "pareto" | "efficiency";
    bayes_bench: boolean;
    live_bedrock_ergo?: boolean;
    max_rollouts: number;
    max_iterations: number;
    seed: number;
    split: { train: number; validation: number; test: number };
  };
  waves: {
    wave_0_decay: boolean;
    wave_0_drift: boolean;
    wave_3_ratchet: boolean;
  };
  notes: string;
  spec_sha256: string;
}

export interface DetachedResultBundle {
  schema: "chamuyador.detached_result.v1";
  experiment_id: string;
  spec_sha256: string;
  result_sha256?: string;
  completed_at: string;
  execution_environment: {
    mode: string;
    host_is_hydrogen: boolean;
    target_runtime: string;
    sdk: Record<string, unknown>;
  };
  provenance: string;
  skill: string;
  lint_summary: Record<string, unknown>;
  strands_result: StrandsRun;
  ratchet_summary: { monotonic_verified: boolean; champion_score: number; lift: number } | null;
  seven_gate: SevenGateReport;
}

export interface SevenGateReport {
  status: "AUTO_PROMOTE" | "BLOCKED" | "UNDERPOWERED";
  gates: Record<string, boolean>;
  passed_count: number;
  total_gates: number;
  underpowered: boolean;
  n_samples: number;
  min_samples: number;
  fdr_q: number;
  ci_vs_noskill: { mean_diff: number; ci_low: number; ci_high: number; p_value: number; n: number };
  ci_vs_baseline: { mean_diff: number; ci_low: number; ci_high: number; p_value: number; n: number };
  gravity_gain: number;
  diversity_drop_pct: number;
  unstable_judge_rate: number;
  worst_capacity_drop_pct: number;
}

export interface OpportunityItem {
  id: string;
  kind: string;
  skill: string;
  impact: string;
  effort: string;
  title: string;
  rationale: string;
  status: string;
}

export interface Snapshot {
  schema: string;
  generated_at: string;
  version: string;
  model_policy: ModelPolicy;
  provenance_note: string;
  agent_card: Record<string, unknown>;
  agent_skills_verified: string[];
  layer_check: { ok: boolean; scanned_files: number; findings: unknown[] };
  lint: {
    ok: boolean;
    version: string;
    skills_checked: number;
    phases_checked: number;
    dead_knobs: number;
    tier1_count: number;
    warn_count: number;
    findings: { severity: string; code: string; file: string; detail: string }[];
  };
  catalog: {
    version: string;
    core: {
      name: string;
      version: string;
      category: string;
      description: string;
      skill_tokens: number;
      knobs: Record<string, unknown>;
      templates_count: number;
      contracts_count: number;
      phases_count: number;
      skill_md: string;
      ledger: string;
    };
    skills: SkillEntry[];
    phases: PhaseInfo[];
    contracts: SharedContract[];
  };
  validation_lab: {
    profiles: ValidationProfile[];
    blind_spots: { id: string; title: string; severity: string; status: string; detail: string }[];
  };
  ratchet: RatchetData;
  strands_runs: StrandsRun[];
  map_elites: {
    brevity_bins: string[];
    rigor_bins: string[];
    filled_cells: number;
    total_cells: number;
    islands: { id: string; label: string; weights: Record<string, number> }[];
    cells: { brevity: string; rigor: string; champion: string | null; score: number | null; members: string[] }[];
  };
  capacities: { id: string; label: string; no_skill: number; past: number; present: number }[];
  three_way_compares: {
    skill: string;
    prompt: string;
    lanes: { phase: string; no_skill: string; past: string; present: string }[];
  }[];
  decay: {
    kept_count: number;
    evicted_count: number;
    kept: MemoryItem[];
    evicted: MemoryItem[];
  };
  baseline_radar?: {
    schema: string;
    generated_at: string;
    summary: {
      stacks_baselined: number;
      historical_runs_archived: number;
      assets_indexed: number;
      hot_shared_phases_count: number;
      variant_candidates_count: number;
      deferred_low_usage_count: number;
      verified_divergences_count: number;
      atomic_records_count?: number;
      timeline_milestones_count?: number;
      forge_experiments_count?: number;
    };
    comparison_sheet?: BaselineComparisonSheet;
    atomic_ledger?: AtomicLedgerRecord[];
    evolution_timeline?: EvolutionTimelineNode[];
    aggressive_possibility_forge?: PossibilityForgeBet[];
    pasteable_model_prompts?: PasteableModelPrompt[];
    stack_divergence_matrix: Record<string, unknown>;
    usage_x_divergence_radar: Record<string, unknown>;
    amplify_db_backup_bundle: {
      schema: string;
      generated_at: string;
      counts: Record<string, number>;
      model_baselines: Record<string, unknown>[];
      historical_runs: Record<string, unknown>[];
      run_assets: Record<string, unknown>[];
      phase_usage_opportunities: Record<string, unknown>[];
    };
  };
  research_permutation_profile?: Record<string, unknown>;
  drift: {
    retired_candidates: string[];
    estimated_tokens_saved_per_turn: number;
    assessments: DriftAssessment[];
  };
  opportunities: OpportunityItem[];
  asi_traces: { id: string; file: string; line: number; code: string; severity: string; root_cause: string; mutation_op: string }[];
  variants: { id: string; scope: string; skill: string; rule: string; applies_when: string; breaks_when: string }[];
  casebook: { id: string; shelf: string; skill: string; phase: string; title: string; delta: number | null; tag: string; source: string }[];
  evolution_ledger: { run_id: string; date: string; rubric: string; score: number; provenance: string; note: string }[];
  seven_gate: SevenGateReport;
  sample_detached_spec: DetachedSpec;
  internal_fleet: InternalFleetRun;
  connected_pipeline?: ConnectedPipelineReport | null;
  velocity_report?: VelocityReport | null;
  scoring_lab?: {
    provenance: string;
    bradley_terry_elo: Record<string, { elo: number; ci_low: number; ci_high: number }>;
    consistency_demo: {
      pass_at_3_flaky_skill: number;
      pass_pow_3_flaky_skill: number;
      pass_at_3_reliable_skill: number;
      pass_pow_3_reliable_skill: number;
      takeaway: string;
    };
    judgebench_probe: { caught_count: number; total_traps: number; all_caught: boolean };
  } | null;
  cross_model_lab?: {
    schema?: string;
    provenance: string;
    paid_calls_executed: number;
    auto_remote_allowed?: boolean;
    approval_required?: boolean;
    region?: string;
    family_count: number;
    families: {
      id?: string;
      family: string;
      display_name?: string;
      role?: string;
      profiles?: string[];
      account_status?: string;
      policy_role?: string;
      phase_strength?: string;
      stolen_pattern: string;
    }[];
    latest_live_run?: CrossModelLiveRun | null;
  } | null;
  routing_lab?: {
    provenance: string;
    prompts_count: number;
    holdout_count: number;
    boundary_count: number;
    results: { strategy: string; accuracy: number; correct: number; total: number; abstention_accuracy: number; startup_discovery_tokens: number }[];
    holdout: { correct: number; total: number; accuracy: number; abstention_accuracy: number };
    boundary: { correct: number; total: number; accuracy: number; abstention_accuracy: number };
  } | null;
  ecosystem_review?: {
    provenance: string;
    health_score: number;
    summary: {
      installable_skill_md_count: number;
      subskills_count: number;
      phases_count: number;
      contracts_count: number;
      total_eval_cases: number;
      layer_ok: boolean;
      lint_clean: boolean;
      untagged_hard_caps: number;
    };
    strands_cascade: {
      skills_checked: number;
      passed_count: number;
      escalated_count: number;
      fast_resolved_rate: number;
    };
    overlap_watch: { pair: string; combined: number; flag: string }[];
    missing_shared_phases: { candidate_phase: string; appearing_in_count: number; recommendation: string }[];
    orphan_phases: string[];
    thin_eval_skills: { skill: string; cases: number }[];
    bass_tab_check: { ok: boolean; checked: boolean; event_count?: number };
    recommendations: { priority: string; area: string; action: string }[];
  } | null;
  prompt_hierarchy?: {
    schema: string;
    generated_at: string;
    provenance: string;
    ideas_total: number;
    ideas_probed: number;
    graduated_to_t2_count: number;
    tiers: {
      tier: string;
      name: string;
      cost_band: string;
      latency: string;
      repeat_cadence: string;
      focus: string;
      graduation_gate: string;
    }[];
    library_snapshot: {
      id: string;
      target_skill: string;
      phase_candidate: string;
      hypothesis: string;
      failure_mode_prevented: string;
      counter_balance: string;
      micro_probes: string[];
      tier_status: string;
      runs: number;
      pass_at_3: number;
      pass_pow_3: number;
      live_probe_model?: string;
      last_learning: string;
    }[];
  } | null;
}

export interface VelocityReport {
  schema: string;
  fast_lane_count: number;
  media_barrier_count: number;
  lanes: { skill: string; lane: string; reason: string; variant: string; fast_promote: boolean }[];
  phase_variants: { file: string; base_phase: string; variant: string; env: string; prevents: string; words: number }[];
  shared_phases: { phase_id: string; used_by: string[]; reuse_count: number }[];
  creative_drives: Record<string, string>[];
  strands_opportunities: {
    adopted_count: number;
    missed_count: number;
    parallel_fast_lane_workers: number;
    opportunities: { symbol: string; module: string; impact: string; status: string }[];
  };
}

export interface ConnectedPipelineReport {
  schema: string;
  generated_at: string;
  provenance: string;
  skills_count: number;
  phases_count: number;
  backups_recorded: string[];
  conversation_flows: {
    files_scanned: number;
    total_events: number;
    total_signals: number;
    weighted_signal_sum: number;
    accept_rate: number;
    signals: Record<string, number>;
    skills_seen: Record<string, number>;
    top_missed_phases: { phase_id: string; count: number }[];
    ready_for_blind_maintenance: string[];
  };
  memory_decay: { files_scanned: number; kept_count: number; evicted_count: number };
  eval_summary: {
    skills_evaluated: number;
    total_cases: number;
    seven_gate_status: string;
    passed_gates: string;
    scores: { skill: string; cases: number; overall: number }[];
  };
  optimizer_runs: {
    skill: string;
    best_candidate_id: string;
    improved: boolean;
    candidates_evaluated: number;
    output_score?: number | null;
    capacity_score?: number | null;
    efficiency_score?: number | null;
    provenance: string;
  }[];
  authority_mode: string;
  chamuyo_update_settings?: { update_mode: string; remote_location: string | null; bus_drain_on_run: boolean };
  local_proposals?: { file: string; skill: string; kind: string }[];
  ratchet: { monotonic_verified: boolean; champion_score: number; lift: number; generations: number };
  self_optimize: { verdict: string; agents_count: number; frozen_lock_intact: boolean; frozen_anchors_count: number };
  bus_scheduler: {
    poll_interval_hours: number;
    queued_count: number;
    proposals_pending: number;
    queued_tasks: { task_id: string; queue: string; skill: string }[];
  };
}

export interface InternalAgentProfile {
  id: string;
  role: string;
  counterpart_lock: string;
  charter: string;
  tools: string[];
  owns: string;
  strands_name: string;
  bound_tools: string[];
  charter_md: string;
}

export interface AgentHandoff {
  step: number;
  trace_id: string;
  span_id: string;
  from_agent: string;
  to_agent: string;
  agent_name: string;
  charter_bound: boolean;
  tool_count: number;
  status: string;
  summary: string;
  metrics: Record<string, unknown>;
  elapsed_ms: number;
}

export interface SelfAnchorResult {
  id: string;
  kind: string;
  must_catch: string;
  baseline: { anchor_score: number; caught: boolean; efficiency_score: number; reason: string };
  candidate: { anchor_score: number; caught: boolean; efficiency_score: number; reason: string };
}

export interface InternalFleetRun {
  schema: string;
  provenance: string;
  model_policy?: ModelPolicy;
  trace_id: string;
  completed_at: string;
  sdk: {
    strands_agents: string;
    agent_class: string;
    model_class?: string;
    model_id?: string;
    region?: string;
    optimizer_class: string;
    search: string;
    score_model: string;
    selection: string;
    live_bedrock_ergo?: boolean;
  };
  agents: InternalAgentProfile[];
  handoffs: AgentHandoff[];
  frozen_anchors: {
    anchor_version: string;
    description: string;
    fixtures: { id: string; kind: string; must_catch: string }[];
  };
  counterpart_checks: {
    valid_pair: { ok: boolean; code: string; target_agent?: string; frozen_evaluator?: string };
    blocked_self_grade: { ok: boolean; code: string; detail?: string };
  };
  self_optimization: {
    target: string;
    baseline_knobs: Record<string, number | string | boolean>;
    candidate_knobs: Record<string, number | string | boolean>;
    baseline_anchor_avg: number;
    candidate_anchor_avg: number;
    baseline_efficiency_avg: number;
    candidate_efficiency_avg: number;
    all_anchors_caught: boolean;
    candidates_evaluated: number;
    improved_flag: boolean;
    verdict: string;
    seven_gate: SevenGateReport;
    anchor_results: SelfAnchorResult[];
  };
  self_negative_memory: {
    id: string;
    rule: string;
    caught: boolean;
    delta?: number;
    code?: string;
    reason: string;
  }[];
}

export interface CrossModelEvaluation {
  score: number;
  raw_score: number;
  veto_fired: boolean;
  failed_ids: string[];
  passed: boolean;
  chat_friction_passed: boolean;
  artifact_guards_ok: boolean;
  artifact_defects: string[];
  domain_notes?: Record<string, unknown>;
  assertions?: { id: string; kind: string; tier1: boolean; passed: boolean }[];
}

export interface CrossModelOutputRow {
  slot_id: string;
  family: string;
  display_name: string;
  provider: string;
  model_id: string | null;
  transport: string | null;
  status: string;
  latency_ms: number;
  finish_reason?: string | null;
  usage?: { input_tokens?: number | null; output_tokens?: number | null; total_tokens?: number | null } | null;
  output_text: string;
  reasoning_preview?: string;
  error?: string | null;
  remediation?: string | null;
  evaluation: CrossModelEvaluation | null;
}

export interface CrossModelLeaderboardRow {
  slot_id: string;
  display_name: string;
  provider: string;
  family: string;
  model_id: string | null;
  transport: string | null;
  status: string;
  remediation?: string | null;
  executed_count: number;
  passed_count: number;
  pass_rate: number | null;
  avg_score: number | null;
  avg_latency_ms: number | null;
  total_tokens: number;
}

export interface CrossModelPromptResult {
  skill: string;
  case_name: string;
  prompt: string;
  phases: string[];
  outputs: CrossModelOutputRow[];
}

export interface CrossModelLiveRun {
  schema: string;
  generated_at: string;
  started_at?: string;
  provenance: string;
  auto_remote_allowed: boolean;
  approval_required: boolean;
  region: string;
  paid_calls_executed: number;
  live_slot_count: number;
  blocked_slot_count: number;
  leaderboard: CrossModelLeaderboardRow[];
  prompt_results: CrossModelPromptResult[];
}

export interface BaselineComparisonCell {
  state: string;
  raw_self_state: string;
  audited_override: boolean;
  audit_reason: string | null;
  escape_velocity: number | null;
  pass1_tell: string;
  notes: string;
  artifact_ref: string;
}

export interface BaselineComparisonSheet {
  schema: string;
  stacks: {
    folder_name: string;
    baseline_id: string;
    display_name: string;
    stack_key: string;
    client: string;
    tier: string;
    native_count: number;
    degraded_count: number;
    honest_refusal_count: number;
    avg_escape_velocity: number | null;
    calibration: string;
    audit_flags: string[];
    signature_strength: string;
  }[];
  probes: {
    probe_id: string;
    block: string;
    dimension: string;
    cells: Record<string, BaselineComparisonCell>;
  }[];
}

export interface AtomicLedgerRecord {
  id: string;
  date: string;
  verdict: "PASS" | "FAIL" | "VETO" | "AUDIT_CORRECTION" | "HONEST_REFUSAL";
  stack: string;
  skill: string;
  probe_or_phase: string;
  prompt: string;
  result_snippet: string;
  why: string;
  rule_or_fix_born: string;
}

export interface EvolutionTimelineNode {
  id: string;
  date: string;
  version: string;
  category: "milestone" | "failure-caught" | "breakthrough" | "permutation" | "baseline-audit";
  title: string;
  trigger_prompt: string;
  before_metric: string;
  after_metric: string;
  delta_label: string;
  what_changed: string;
  linked_atomic_ids: string[];
}

export interface PossibilityForgeBet {
  id: string;
  strategy: string;
  title: string;
  bold_hypothesis: string;
  contrarian_bet: string;
  target_phases: string[];
  starter_prompt: string;
  test_design: string;
  kill_criterion: string;
}

export interface PasteableModelPrompt {
  id: string;
  label: string;
  duration: string;
  description: string;
  prompt: string;
}
