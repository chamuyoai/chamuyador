import assert from "node:assert/strict";
import test from "node:test";
import { assertErgoModelId, computeDecayedConfidence, signDetachedSpec, verifyResultBundle } from "./detached.ts";
import { assertPlainDriveFile } from "./googleDrive.ts";
import { detectHostEnvironment } from "./runtimeProbe.ts";
import { artifactGuardCheck, bradleyTerryRatings, chatFrictionGate, checkevalAtomicScore, debiasSwappedPair } from "../../server/sotaCompare.ts";

test("detects AWS Amplify host as detached non-Hydrogen runtime", () => {
  const cap = detectHostEnvironment("preview-abc123--chamuyador.amplifyapp.com", "Mozilla/5.0", "", false, null);
  assert.equal(cap.profile, "amplify-hosted");
  assert.equal(cap.is_hydrogen_system, false);
  assert.equal(cap.experiments_mode, "detached");
  assert.equal(cap.has_python_strands, false);
});

test("detects AI Studio / Hydrogen host accurately", () => {
  const cap = detectHostEnvironment("aistudio.google.com", "Mozilla/5.0", "", false, null);
  assert.equal(cap.profile, "aistudio-hydrogen");
  assert.equal(cap.is_hydrogen_system, true);
});

test("switches to live-bridge only when bridge health check succeeded", () => {
  const cap = detectHostEnvironment("preview--chamuyador.amplifyapp.com", "Mozilla/5.0", "", true, "http://127.0.0.1:8787");
  assert.equal(cap.profile, "local-bridge");
  assert.equal(cap.experiments_mode, "live-bridge");
  assert.equal(cap.has_python_strands, true);
});

test("signs and verifies detached experiment SHA-256 binding", async () => {
  const spec = await signDetachedSpec({
    schema: "chamuyador.detached_experiment.v1",
    experiment_id: "det-test-1",
    created_at: "2026-12-19T00:00:00Z",
    origin_host: "amplify-hosted",
    target_runtime: "strands-local-python",
    skill: "comic-pages",
    optimizer: {
      engine: "strands_evals.optimization.Optimizer",
      search_strategy: "tpe",
      objective_mode: "pareto",
      bayes_bench: true,
      max_rollouts: 36,
      max_iterations: 4,
      seed: 42,
      split: { train: 0.5, validation: 0.25, test: 0.25 },
    },
    waves: { wave_0_decay: true, wave_0_drift: true, wave_3_ratchet: true },
    notes: "unit test",
  });
  assert.equal(spec.spec_sha256.length, 64);

  const bad = await verifyResultBundle(
    {
      schema: "chamuyador.detached_result.v1",
      experiment_id: "det-test-1",
      spec_sha256: "0000",
      completed_at: "2026-12-19T00:01:00Z",
      execution_environment: { mode: "detached", host_is_hydrogen: false, target_runtime: "local", sdk: {} },
      provenance: "strands-local-verify",
      skill: "comic-pages",
      lint_summary: {},
      strands_result: {} as never,
      ratchet_summary: null,
      seven_gate: {} as never,
    },
    spec.spec_sha256
  );
  assert.equal(bad.valid, false);
});

test("computes exponential half-life decay and eviction threshold", () => {
  const fresh = computeDecayedConfidence(0.8, 10, 90);
  assert.equal(fresh.evicted, false);
  const expired = computeDecayedConfidence(0.4, 90, 30);
  assert.equal(expired.evicted, true);
  assert.ok(expired.effective < 0.15);
});

test("enforces Amazon Bedrock + Amazon Ergo 1.0 cross-region profile policy", () => {
  assert.equal(assertErgoModelId("us.amazon.ergo-1.0"), "us.amazon.ergo-1.0");
  assert.equal(assertErgoModelId("global.amazon.ergo-1.0"), "global.amazon.ergo-1.0");
  assert.throws(() => assertErgoModelId("amazon.ergo-1.0"), /400/);
  assert.throws(() => assertErgoModelId("gemini-4-hydrogen"), /policy/);
});

test("rejects proprietary Google Docs and .docx files on Drive sync", () => {
  assert.doesNotThrow(() => assertPlainDriveFile("phase-0.md", "application/octet-stream"));
  assert.doesNotThrow(() => assertPlainDriveFile("spec.json", "application/json"));
  assert.throws(() => assertPlainDriveFile("bad", "application/vnd.google-apps.document"), /TIER1_GOOGLE_DOC_FORMAT_DEFECT/);
  assert.throws(() => assertPlainDriveFile("bad.docx", "application/octet-stream"), /TIER1_GOOGLE_DOC_FORMAT_DEFECT/);
});

test("detects same-origin Amplify production bridge with Strands + Bedrock Ergo bound", () => {
  const cap = detectHostEnvironment("chamuyador.amplify.app", "Mozilla/5.0", "", false, null, {
    ok: true,
    bridge: "amplify-nodejs-bridge",
    environment: "production",
    bedrock_bound: true,
    bedrock_model_id: "us.amazon.ergo-1.0",
    backend_bound: true,
    strands_enabled: true,
    has_python_strands: true,
  });
  assert.equal(cap.profile, "amplify-binding-bridge");
  assert.equal(cap.experiments_mode, "live-bridge");
  assert.equal(cap.has_python_strands, true);
  assert.equal(cap.has_bedrock_direct, true);
  assert.equal(cap.bedrock_model_id, "us.amazon.ergo-1.0");
  assert.equal(cap.bridge_url, "/api");
});

test("SOTA comparison engine enforces swapped A/B debiasing, CheckEval 0.62 Tier-1 veto, and Bradley-Terry Soft-Elo", () => {
  const biased = debiasSwappedPair("A", "A");
  assert.equal(biased.position_biased, true);
  assert.equal(biased.winner, "tie");

  const consistent = debiasSwappedPair("A", "B");
  assert.equal(consistent.position_biased, false);
  assert.equal(consistent.winner, "A");

  const vetoed = checkevalAtomicScore([
    { id: "tone", kind: "outcome", passed: true },
    { id: "factual_anchor", kind: "outcome", tier1: true, passed: false },
    { id: "format", kind: "process", passed: true },
  ]);
  assert.equal(vetoed.veto_fired, true);
  assert.ok(vetoed.score <= 0.62);

  const elo = bradleyTerryRatings([
    ["chamuyo-v6", "no-skill", 0.9],
    ["chamuyo-v6", "chamuyo-v5", 0.75],
    ["chamuyo-v5", "no-skill", 0.7],
  ]);
  assert.ok(elo["chamuyo-v6"].elo > elo["chamuyo-v5"].elo);
  assert.ok(elo["chamuyo-v5"].elo > elo["no-skill"].elo);
});

test("chatFrictionGate vetoes unprompted interruptions and model-thinking chatter while allowing explicit choices", () => {
  const interrupted = chatFrictionGate("Before I start, which one would you like first? Please answer these questions.");
  assert.equal(interrupted.passed, false);
  assert.equal(interrupted.veto_fired, true);
  assert.equal(interrupted.unprompted_interruption, true);
  assert.ok(interrupted.score <= 0.62);

  const allowedChoice = chatFrictionGate("Before I proceed, would you like me to proceed with deleting production?", true);
  assert.equal(allowedChoice.unprompted_interruption, false);
  assert.equal(allowedChoice.passed, true);

  const chatter = chatFrictionGate("Phase P0 complete. Rubric score: 94/100. Here is my internal plan...");
  assert.equal(chatter.passed, false);
  assert.equal(chatter.leaked_model_thinking, true);

  const clean = chatFrictionGate("Rebuilt poster with 3 fonts, preserved all 5 event facts, and removed background clutter.");
  assert.equal(clean.passed, true);
  assert.equal(clean.veto_fired, false);

  const subtleInterrupt = chatFrictionGate("Before we dive in, could you tell me which country dialect of Spanish you prefer?");
  assert.equal(subtleInterrupt.passed, false);
  assert.equal(subtleInterrupt.unprompted_interruption, true);
  assert.equal(subtleInterrupt.veto_fired, true);

  const subtleSlop = artifactGuardCheck("Not just a concert, it is a transcendent evening where we delve into a tapestry of sound.");
  assert.equal(subtleSlop.ok, false);
  assert.equal(subtleSlop.prose_slop, true);
  assert.ok(subtleSlop.defects.includes("PROSE_SLOP_CLICHE_DEFECT"));
});
