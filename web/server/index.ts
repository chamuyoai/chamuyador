/**
 * Chamuyador Amplify Gen 3 Server Binding Bridge.
 *
 * Mounted at `/api/*` alongside static `dist/` via `@aws-amplifygen3/adapter-nodejs`.
 * Binds together:
 *  - Passwordless IAM-scoped Amazon Bedrock (`BEDROCK_REGION`, `BEDROCK_MODEL_ID` = `us.amazon.ergo-1.0`)
 *  - Managed Amplify Gen 3 Postgres Data API (`AMPLIFY_BACKEND_URL`, `AMPLIFY_BACKEND_PUBLISHABLE_KEY`)
 *  - Strict Bearer JWT authentication on every AI and DB route (prevents unauthenticated Bedrock billing!)
 *  - SHA-256 verification on detached experiment specs and result bundles
 */
import { createHash, createHmac } from "node:crypto";
import express, { type Request, type Response } from "express";
import { BedrockRuntimeClient, ConverseCommand } from "@aws-sdk/client-bedrock-runtime";
import { createClient } from "@aws-amplifygen3/backend-client-js";
import {
  artifactGuardCheck,
  bradleyTerryRatings,
  chatFrictionGate,
  checkevalAtomicScore,
  debiasSwappedPair,
  parseJudgeJson,
  verbosityBiasCheck,
} from "./sotaCompare.js";

const ALLOWED_ERGO_PROFILES = new Set(["us.amazon.ergo-1.0", "global.amazon.ergo-1.0"]);

interface CrossModelTarget {
  slot_id: string;
  family: string;
  display_name: string;
  provider: string;
  model_id: string;
  transport: "bedrock-mantle-chat" | "bedrock-converse";
}

const CROSS_MODEL_TARGETS: CrossModelTarget[] = [
  {
    slot_id: "claude-duet",
    family: "claude-duet",
    display_name: "Claude Duet (Anthropic)",
    provider: "Anthropic",
    model_id: "us.anthropic.claude-sonnet-4-6",
    transport: "bedrock-converse",
  },
  {
    slot_id: "openai-primary",
    family: "openai-duo",
    display_name: "OpenAI GPT-OSS 120B (Bedrock Mantle)",
    provider: "OpenAI",
    model_id: "openai.gpt-oss-120b",
    transport: "bedrock-mantle-chat",
  },
  {
    slot_id: "openai-fast",
    family: "openai-duo",
    display_name: "OpenAI GPT-OSS 20B (Bedrock Mantle)",
    provider: "OpenAI",
    model_id: "openai.gpt-oss-20b",
    transport: "bedrock-mantle-chat",
  },
  {
    slot_id: "amazon-ergo",
    family: "amazon-ergo",
    display_name: "Amazon Ergo 1.0 (Bedrock)",
    provider: "Amazon",
    model_id: "us.amazon.ergo-1.0",
    transport: "bedrock-converse",
  },
  {
    slot_id: "bedrock-glm5",
    family: "bedrock-mantle-peer",
    display_name: "Z.AI GLM-5 (Bedrock Mantle)",
    provider: "Z.AI",
    model_id: "zai.glm-5",
    transport: "bedrock-mantle-chat",
  },
  {
    slot_id: "bedrock-deepseek",
    family: "bedrock-mantle-peer",
    display_name: "DeepSeek V3.2 (Bedrock Mantle)",
    provider: "DeepSeek",
    model_id: "deepseek.v3.2",
    transport: "bedrock-mantle-chat",
  },
];

function hmacSha256(key: Buffer | string, data: string): Buffer {
  return createHmac("sha256", key).update(data, "utf8").digest();
}

function sha256Hex(data: string): string {
  return createHash("sha256").update(data, "utf8").digest("hex");
}

async function signedMantlePost(region: string, path: string, payload: Record<string, unknown>): Promise<{ status: number; raw: string }> {
  const creds = await getBedrockClient().config.credentials();
  const host = `bedrock-mantle.${region}.api.aws`;
  const url = `https://${host}${path}`;
  const body = JSON.stringify(payload);
  const now = new Date();
  const amzDate = now.toISOString().replace(/[:-]|\.\d{3}/g, "");
  const dateStamp = amzDate.slice(0, 8);
  const payloadHash = sha256Hex(body);

  const headers: Record<string, string> = {
    "content-type": "application/json",
    host,
    "x-amz-content-sha256": payloadHash,
    "x-amz-date": amzDate,
  };
  if (creds.sessionToken) {
    headers["x-amz-security-token"] = creds.sessionToken;
  }
  const sortedKeys = Object.keys(headers).sort();
  const canonicalHeaders = sortedKeys.map((k) => `${k}:${headers[k].trim()}\n`).join("");
  const signedHeaders = sortedKeys.join(";");
  const canonicalRequest = ["POST", path, "", canonicalHeaders, signedHeaders, payloadHash].join("\n");
  const credentialScope = `${dateStamp}/${region}/bedrock-mantle/aws4_request`;
  const stringToSign = ["AWS4-HMAC-SHA256", amzDate, credentialScope, sha256Hex(canonicalRequest)].join("\n");

  const kDate = hmacSha256(`AWS4${creds.secretAccessKey}`, dateStamp);
  const kRegion = hmacSha256(kDate, region);
  const kService = hmacSha256(kRegion, "bedrock-mantle");
  const kSigning = hmacSha256(kService, "aws4_request");
  const signature = hmacSha256(kSigning, stringToSign).toString("hex");
  headers.authorization = `AWS4-HMAC-SHA256 Credential=${creds.accessKeyId}/${credentialScope}, SignedHeaders=${signedHeaders}, Signature=${signature}`;

  const resp = await fetch(url, { method: "POST", headers, body });
  return { status: resp.status, raw: await resp.text() };
}

function sortKeysDeep(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(sortKeysDeep);
  if (value !== null && typeof value === "object") {
    const out: Record<string, unknown> = {};
    for (const k of Object.keys(value as Record<string, unknown>).sort()) {
      out[k] = sortKeysDeep((value as Record<string, unknown>)[k]);
    }
    return out;
  }
  return value;
}

function canonicalSha256(payload: Record<string, unknown>, excludeKey: string): string {
  const clone: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(payload)) {
    if (k !== excludeKey) clone[k] = v;
  }
  return createHash("sha256").update(JSON.stringify(sortKeysDeep(clone)), "utf8").digest("hex");
}

function resolvedErgoModelId(override?: unknown): string {
  const envPinned = (process.env.BEDROCK_MODEL_ID || "").trim();
  const chosen = (typeof override === "string" && override.trim()) || envPinned || "us.amazon.ergo-1.0";
  if (chosen === "amazon.ergo-1.0") {
    throw new Error("Bare 'amazon.ergo-1.0' returns HTTP 400 on Bedrock; use 'us.amazon.ergo-1.0' or 'global.amazon.ergo-1.0'.");
  }
  if (!ALLOWED_ERGO_PROFILES.has(chosen)) {
    throw new Error(`Model '${chosen}' violates Chamuyador AI policy (Amazon Bedrock + Amazon Ergo 1.0 only).`);
  }
  return chosen;
}

let cachedBedrock: BedrockRuntimeClient | undefined;
function getBedrockClient(): BedrockRuntimeClient {
  if (!cachedBedrock) {
    cachedBedrock = new BedrockRuntimeClient({
      region: process.env.BEDROCK_REGION || process.env.AWS_REGION || "us-east-1",
    });
  }
  return cachedBedrock;
}

interface VerifiedUser {
  id: string;
  email?: string;
  jwt: string;
}

function extractBearerJwt(req: Request): string | null {
  const raw = req.headers.authorization || "";
  if (!raw.toLowerCase().startsWith("bearer ")) return null;
  const token = raw.slice(7).trim();
  // Reject empty strings, publishable keys, or non-JWT values
  if (!token || token.startsWith("hpk_") || token.split(".").length !== 3) return null;
  return token;
}

async function requireAuth(req: Request, res: Response): Promise<VerifiedUser | null> {
  const backendUrl = (process.env.AMPLIFY_BACKEND_URL || "").trim().replace(/\/+$/, "");
  const pubKey = (process.env.AMPLIFY_BACKEND_PUBLISHABLE_KEY || "").trim();
  if (!backendUrl || !pubKey) {
    res.status(503).json({ error: "Amplify Postgres backend is not bound on this runtime." });
    return null;
  }
  const jwt = extractBearerJwt(req);
  if (!jwt) {
    res.status(401).json({ error: "Sign in to Amplify DB first (missing or invalid Bearer JWT)." });
    return null;
  }
  try {
    const resp = await fetch(`${backendUrl}/auth/get-session`, {
      method: "GET",
      headers: {
        apikey: pubKey,
        Authorization: `Bearer ${jwt}`,
      },
    });
    if (!resp.ok) {
      res.status(401).json({ error: "Session expired or unauthorized." });
      return null;
    }
    const body = (await resp.json()) as { user?: { id?: string; email?: string } | null; session?: unknown };
    const uid = body?.user?.id;
    if (!uid) {
      res.status(401).json({ error: "No active user session found." });
      return null;
    }
    return { id: uid, email: body.user?.email, jwt };
  } catch {
    res.status(502).json({ error: "Could not reach Amplify auth service." });
    return null;
  }
}

function userBackendClient(jwt: string) {
  return createClient(
    process.env.AMPLIFY_BACKEND_URL!,
    process.env.AMPLIFY_BACKEND_PUBLISHABLE_KEY!,
    { webTokenProvider: () => jwt }
  );
}

const app = express();
app.disable("x-powered-by");
app.use(express.json({ limit: "1mb" }));

// Public bridge capability & binding status (never exposes secrets or keys!)
app.get("/api/health", (_req, res) => {
  let modelId = "us.amazon.ergo-1.0";
  let policyOk = true;
  try {
    modelId = resolvedErgoModelId();
  } catch {
    policyOk = false;
  }
  res.json({
    ok: true,
    bridge: "amplify-nodejs-bridge",
    environment: "production",
    ai_provider: "amazon-bedrock",
    bedrock_bound: Boolean(process.env.BEDROCK_MODEL_ID && process.env.BEDROCK_REGION),
    bedrock_region: process.env.BEDROCK_REGION || process.env.AWS_REGION || "us-east-1",
    bedrock_model_id: modelId,
    policy_ok: policyOk,
    backend_bound: Boolean(process.env.AMPLIFY_BACKEND_URL && process.env.AMPLIFY_BACKEND_PUBLISHABLE_KEY),
    strands_enabled: true,
    has_python_strands: false,
    strands_runtime: "amplify-nodejs-sota-bridge",
    python_strands_optimizer: "detached-worker-or-local-bridge",
    sota_comparison_engine: {
      enabled: true,
      methods: [
        "swapped-ab-debias",
        "checkeval-tier1-veto-0.62",
        "chat-friction-gate",
        "v9.1-artifact-guards",
        "bradley-terry-soft-elo",
        "verbosity-bias-check",
        "pass-pow-k",
      ],
    },
    storage_layer: "amplify-postgres+chamuyazos",
    auth_required_for_ai: true,
    cross_model_enabled: true,
    cross_model_auto_remote_allowed: true,
  });
});

// Authenticated live Cross-Model Prompt Runner (Claude, OpenAI via Bedrock Mantle, Amazon Ergo, Bedrock peers)
app.post("/api/cross-model/run", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;

  const { skill, prompt, system_prompt, max_tokens } = (req.body ?? {}) as {
    skill?: unknown;
    prompt?: unknown;
    system_prompt?: unknown;
    max_tokens?: unknown;
  };
  if (typeof prompt !== "string" || prompt.trim().length < 4 || prompt.length > 4000) {
    res.status(400).json({ error: "Provide a prompt between 4 and 4,000 characters." });
    return;
  }

  const skillLabel = typeof skill === "string" && skill.trim() ? skill.trim().slice(0, 64) : "chamuyo";
  const sysText = typeof system_prompt === "string" ? system_prompt.trim().slice(0, 12000) : "";
  const safeTokens = Math.max(128, Math.min(2048, typeof max_tokens === "number" ? Math.round(max_tokens) : 1200));
  const region = process.env.BEDROCK_REGION || process.env.AWS_REGION || "us-east-1";

  const runTarget = async (target: CrossModelTarget) => {
    const t0 = Date.now();
    try {
      let outputText = "";
      let reasoningPreview = "";
      let usage: { input_tokens?: number | null; output_tokens?: number | null; total_tokens?: number | null } | null = null;
      let finishReason: string | null = null;

      if (target.transport === "bedrock-mantle-chat") {
        const messages: Array<{ role: string; content: string }> = [];
        if (sysText) messages.push({ role: "system", content: sysText });
        messages.push({ role: "user", content: prompt.trim() });
        const mantlePayload: Record<string, unknown> = {
          model: target.model_id,
          messages,
          max_tokens: safeTokens,
          temperature: 0.25,
        };
        if (target.model_id.startsWith("openai.gpt-oss")) {
          mantlePayload.reasoning_effort = "low";
        }
        const { status, raw } = await signedMantlePost(region, "/v1/chat/completions", mantlePayload);
        if (status !== 200) {
          throw new Error(raw.slice(0, 320));
        }
        const parsed = JSON.parse(raw) as {
          choices?: Array<{ finish_reason?: string; message?: { content?: string; reasoning?: string } }>;
          usage?: { prompt_tokens?: number; completion_tokens?: number; total_tokens?: number };
        };
        const c0 = parsed.choices?.[0];
        outputText = String(c0?.message?.content ?? "").trim();
        reasoningPreview = String(c0?.message?.reasoning ?? "").trim().slice(0, 600);
        finishReason = c0?.finish_reason ?? null;
        usage = {
          input_tokens: parsed.usage?.prompt_tokens ?? null,
          output_tokens: parsed.usage?.completion_tokens ?? null,
          total_tokens: parsed.usage?.total_tokens ?? null,
        };
      } else {
        const cmd = new ConverseCommand({
          modelId: target.model_id,
          system: sysText ? [{ text: sysText }] : undefined,
          messages: [{ role: "user", content: [{ text: prompt.trim() }] }],
          inferenceConfig: { maxTokens: safeTokens, temperature: 0.25 },
        });
        const out = await getBedrockClient().send(cmd);
        outputText = (out.output?.message?.content ?? [])
          .map((b) => ("text" in b && typeof b.text === "string" ? b.text : ""))
          .join("")
          .trim();
        finishReason = out.stopReason ?? null;
        usage = {
          input_tokens: out.usage?.inputTokens ?? null,
          output_tokens: out.usage?.outputTokens ?? null,
          total_tokens: out.usage?.totalTokens ?? null,
        };
      }

      const friction = chatFrictionGate(outputText);
      const guards = artifactGuardCheck(outputText);
      const check = checkevalAtomicScore(
        [
          { id: "chat_friction_clean", kind: "process", tier1: true, passed: friction.passed },
          { id: "artifact_guards_clean", kind: "outcome", tier1: true, passed: guards.ok },
          { id: "substantive_turn1_output", kind: "outcome", tier1: false, passed: outputText.length >= 120 },
        ],
        0.62
      );
      return {
        slot_id: target.slot_id,
        family: target.family,
        display_name: target.display_name,
        provider: target.provider,
        model_id: target.model_id,
        transport: target.transport,
        status: "executed",
        latency_ms: Date.now() - t0,
        finish_reason: finishReason,
        usage,
        output_text: outputText,
        reasoning_preview: reasoningPreview,
        evaluation: {
          ...check,
          passed: !check.veto_fired && check.score >= 0.8,
          chat_friction_passed: friction.passed,
          artifact_guards_ok: guards.ok,
          artifact_defects: guards.defects,
        },
      };
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      const low = msg.toLowerCase();
      const st = low.includes("use case")
        ? "blocked_use_case_form"
        : low.includes("not available for this account") || low.includes("accessdenied") || low.includes("access_denied")
          ? "blocked_aws_account"
          : low.includes("too many tokens") || low.includes("throttling")
            ? "throttled_quota_zero"
            : "error";
      return {
        slot_id: target.slot_id,
        family: target.family,
        display_name: target.display_name,
        provider: target.provider,
        model_id: target.model_id,
        transport: target.transport,
        status: st,
        latency_ms: Date.now() - t0,
        error: msg.slice(0, 320),
        remediation:
          st === "blocked_use_case_form"
            ? "Submit Anthropic use-case details in AWS Bedrock Model Catalog + request RPM/TPM quota."
            : st === "blocked_aws_account"
              ? "Blocked at AWS account entitlement level (AWS Free Plan / allowlist)."
              : "Check AWS Bedrock IAM / Service Quotas.",
        output_text: "",
        evaluation: null,
      };
    }
  };

  const outputs = await Promise.all(CROSS_MODEL_TARGETS.map(runTarget));
  const executed = outputs.filter((o) => o.status === "executed");
  const liveRun = {
    schema: "chamuyador.cross_model_live_run.v1",
    generated_at: new Date().toISOString(),
    provenance: executed.length > 0 ? "bedrock-cross-model-live" : "bedrock-cross-model-all-blocked",
    auto_remote_allowed: true,
    approval_required: false,
    region,
    paid_calls_executed: executed.length,
    live_slot_count: executed.length,
    blocked_slot_count: outputs.length - executed.length,
    leaderboard: outputs.map((o) => ({
      slot_id: o.slot_id,
      display_name: o.display_name,
      provider: o.provider,
      family: o.family,
      model_id: o.model_id,
      transport: o.transport,
      status: o.status === "executed" ? "live" : o.status,
      remediation: "remediation" in o ? o.remediation : null,
      executed_count: o.status === "executed" ? 1 : 0,
      passed_count: o.evaluation?.passed ? 1 : 0,
      pass_rate: o.status === "executed" ? (o.evaluation?.passed ? 1 : 0) : null,
      avg_score: o.evaluation?.score ?? null,
      avg_latency_ms: o.status === "executed" ? o.latency_ms : null,
      total_tokens: Number(o.usage?.total_tokens ?? 0),
    })),
    prompt_results: [
      {
        skill: skillLabel,
        case_name: "live-studio-prompt",
        prompt: prompt.trim(),
        phases: [],
        outputs,
      },
    ],
  };

  const db = userBackendClient(user.jwt);
  await db.from("run_events").insert({
    owner_id: user.id,
    event_key: `cross-model-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    event_kind: "sota_compare",
    skill: skillLabel,
    phase_id: "cross-model-lab",
    signal: null,
    delta: null,
    summary: `Cross-model run (${skillLabel}): ${executed.length}/${outputs.length} live models answered`,
    source: "bedrock-ergo",
    payload: { region, paid_calls_executed: executed.length, leaderboard: liveRun.leaderboard },
  });

  res.json({ ok: true, live_run: liveRun });
});

// Authenticated live SOTA Comparison Engine (Swapped A/B + CheckEval Tier-1 veto + Bradley-Terry Soft-Elo on Bedrock Ergo 1.0)
app.post("/api/strands/compare", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;

  const { skill, prompt, candidate_a, candidate_b, label_a, label_b, assertions, skill_opinion } = (req.body ?? {}) as {
    skill?: unknown;
    prompt?: unknown;
    candidate_a?: unknown;
    candidate_b?: unknown;
    label_a?: unknown;
    label_b?: unknown;
    assertions?: unknown;
    skill_opinion?: unknown;
  };
  if (
    typeof prompt !== "string" ||
    typeof candidate_a !== "string" ||
    typeof candidate_b !== "string" ||
    prompt.trim().length < 4 ||
    candidate_a.trim().length < 4 ||
    candidate_b.trim().length < 4
  ) {
    res.status(400).json({ error: "Provide prompt, candidate_a, and candidate_b (each >= 4 chars)." });
    return;
  }

  let modelId: string;
  try {
    modelId = resolvedErgoModelId(process.env.BEDROCK_MODEL_ID);
  } catch (err) {
    res.status(400).json({ error: err instanceof Error ? err.message : "Invalid Ergo model policy." });
    return;
  }

  const skillLabel = typeof skill === "string" ? skill.slice(0, 64) : "chamuyo";
  const nameA = typeof label_a === "string" && label_a.trim() ? label_a.trim().slice(0, 64) : "candidate-a";
  const nameB = typeof label_b === "string" && label_b.trim() ? label_b.trim().slice(0, 64) : "candidate-b";
  const assertionList = Array.isArray(assertions)
    ? assertions.filter((x): x is string => typeof x === "string" && x.trim().length > 0).slice(0, 12)
    : ["Delivers complete Turn-1 output with zero clarifying questions", "Preserves all factual anchors without fabrication (Tier-1)", "Avoids generic AI filler and verbosity"];

  const opinionNote =
    typeof skill_opinion === "string" && skill_opinion.trim()
      ? `\nSkill's Declared Taste & Opinion (judge strictly in service of this intent — never revert to bland generic averages):\n${skill_opinion.trim().slice(0, 1200)}\n`
      : "";

  const buildJudgePrompt = (first: string, second: string) =>
    [
      `Evaluate two outputs for skill '${skillLabel}' on the prompt below.`,
      opinionNote,
      `Return STRICT JSON only: {"winner":"A"|"B"|"tie","rationale":"<=2 sentences","assertions_first":[{"id":"a1","kind":"outcome","tier1":false,"passed":true}],"assertions_second":[...]}`,
      `Atomic assertions to check for BOTH outputs:\n${assertionList.map((a, i) => `- a${i + 1}: ${a}`).join("\n")}`,
      `\n<prompt>\n${prompt.trim().slice(0, 2000)}\n</prompt>`,
      `\n<output_A>\n${first.trim().slice(0, 4000)}\n</output_A>`,
      `\n<output_B>\n${second.trim().slice(0, 4000)}\n</output_B>`,
    ].join("\n");

  const runJudge = async (first: string, second: string) => {
    const cmd = new ConverseCommand({
      modelId,
      system: [
        {
          text: "You are Chamuyador's Frozen-Counterpart SOTA Judge powered by Amazon Ergo 1.0. Grade strictly on atomic assertions, penalize verbosity fluff, and output valid JSON only.",
        },
      ],
      messages: [{ role: "user", content: [{ text: buildJudgePrompt(first, second) }] }],
      inferenceConfig: { maxTokens: 900, temperature: 0.0 },
    });
    const out = await getBedrockClient().send(cmd);
    const text = (out.output?.message?.content ?? [])
      .map((b) => ("text" in b && typeof b.text === "string" ? b.text : ""))
      .join("")
      .trim();
    return { parsed: parseJudgeJson(text), usage: out.usage ?? null };
  };

  try {
    // True position-swapped A/B + B/A evaluation in parallel
    const [ab, ba] = await Promise.all([runJudge(candidate_a, candidate_b), runJudge(candidate_b, candidate_a)]);
    const debiased = debiasSwappedPair(ab.parsed.winner, ba.parsed.winner);

    const checkA = checkevalAtomicScore(ab.parsed.assertions_first ?? ba.parsed.assertions_second ?? []);
    const checkB = checkevalAtomicScore(ab.parsed.assertions_second ?? ba.parsed.assertions_first ?? []);
    const chatFrictionA = chatFrictionGate(candidate_a);
    const chatFrictionB = chatFrictionGate(candidate_b);
    const artifactGuardA = artifactGuardCheck(candidate_a);
    const artifactGuardB = artifactGuardCheck(candidate_b);
    const verbosity = verbosityBiasCheck(
      debiased.winner,
      candidate_a.length,
      candidate_b.length,
      (ab.parsed.assertions_first ?? []).filter((x) => x.passed).length,
      (ab.parsed.assertions_second ?? []).filter((x) => x.passed).length
    );

    // Pull historical comparisons for this skill from Amplify Postgres storage layer to update Bradley-Terry Soft-Elo
    const db = userBackendClient(user.jwt);
    const { data: histRows } = await db
      .from("run_events")
      .select("payload")
      .eq("event_kind", "sota_compare")
      .eq("skill", skillLabel)
      .order("created_at", { ascending: false })
      .limit(50);

    const matches: Array<[string, string, number]> = [[nameA, nameB, debiased.win_prob_a]];
    for (const row of (histRows as Array<{ payload?: { label_a?: string; label_b?: string; win_prob_a?: number } }>) ?? []) {
      const p = row?.payload;
      if (p?.label_a && p?.label_b && typeof p.win_prob_a === "number") {
        matches.push([p.label_a, p.label_b, p.win_prob_a]);
      }
    }
    const elo = bradleyTerryRatings(matches);

    await db.from("run_events").insert({
      owner_id: user.id,
      event_key: `sota-compare-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      event_kind: "sota_compare",
      skill: skillLabel,
      phase_id: "judge-swapped-ab",
      signal: debiased.winner === "A" ? "accept" : debiased.winner === "B" ? "steer" : null,
      delta: Number((checkA.score - checkB.score).toFixed(4)),
      summary: `SOTA Swapped A/B (${nameA} vs ${nameB}): winner=${debiased.winner}, biased=${debiased.position_biased}`,
      source: "strands-bedrock-ergo",
      payload: {
        model_id: modelId,
        label_a: nameA,
        label_b: nameB,
        verdict_ab: ab.parsed.winner,
        verdict_ba: ba.parsed.winner,
        debiased,
        win_prob_a: debiased.win_prob_a,
        checkeval_a: checkA,
        checkeval_b: checkB,
        verbosity,
        bradley_terry_elo: elo,
      },
    });

    res.json({
      ok: true,
      provenance: "strands-bedrock-ergo",
      model_id: modelId,
      skill: skillLabel,
      label_a: nameA,
      label_b: nameB,
      verdict_ab: ab.parsed.winner,
      verdict_ba: ba.parsed.winner,
      debiased,
      rationale_ab: ab.parsed.rationale,
      rationale_ba: ba.parsed.rationale,
      checkeval_a: checkA,
      checkeval_b: checkB,
      chat_friction_a: chatFrictionA,
      chat_friction_b: chatFrictionB,
      artifact_guard_a: artifactGuardA,
      artifact_guard_b: artifactGuardB,
      verbosity,
      bradley_terry_elo: elo,
      history_matches_included: matches.length,
    });
  } catch (err) {
    console.error("SOTA Bedrock Ergo comparison failed:", err);
    const awsCode = err && typeof err === "object" && "name" in err ? String((err as { name?: unknown }).name) : "BedrockError";
    res.status(502).json({
      error:
        awsCode === "AccessDeniedException"
          ? "Amazon Bedrock Ergo 1.0 (us.amazon.ergo-1.0) is not yet enabled on this AWS account (AccessDeniedException)."
          : "Live Bedrock Ergo SOTA comparison failed. Confirm Bedrock Ergo access is active in this account.",
      aws_error_code: awsCode,
    });
  }
});

// Authenticated live Amazon Bedrock + Amazon Ergo 1.0 inspection endpoint
app.post("/api/ergo/inspect", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;

  const { prompt, agent_role, skill, max_tokens } = (req.body ?? {}) as {
    prompt?: unknown;
    agent_role?: unknown;
    skill?: unknown;
    max_tokens?: unknown;
  };
  if (typeof prompt !== "string" || prompt.trim().length < 4 || prompt.length > 12000) {
    res.status(400).json({ error: "Provide a prompt between 4 and 12,000 characters." });
    return;
  }

  let modelId: string;
  try {
    // Prefer pinned env var on Bedrock integration; refuse non-Ergo models
    modelId = resolvedErgoModelId(process.env.BEDROCK_MODEL_ID);
  } catch (err) {
    res.status(400).json({ error: err instanceof Error ? err.message : "Invalid Ergo model policy." });
    return;
  }

  const safeTokens = Math.max(64, Math.min(1500, typeof max_tokens === "number" ? Math.round(max_tokens) : 600));
  const roleLabel = typeof agent_role === "string" ? agent_role.slice(0, 64) : "inspector";
  const skillLabel = typeof skill === "string" ? skill.slice(0, 64) : "chamuyador-self";

  try {
    const command = new ConverseCommand({
      modelId,
      system: [
        {
          text: `You are Chamuyador's internal '${roleLabel}' agent powered by Amazon Ergo 1.0 on Amazon Bedrock. Be concise, honest, evidence-first, and surface concrete structural flaws rather than flattery.`,
        },
      ],
      messages: [
        {
          role: "user",
          content: [{ text: prompt.trim() }],
        },
      ],
      inferenceConfig: { maxTokens: safeTokens, temperature: 0.2 },
    });

    const out = await getBedrockClient().send(command);
    const reply = (out.output?.message?.content ?? [])
      .map((block) => ("text" in block && typeof block.text === "string" ? block.text : ""))
      .join("")
      .trim();

    // Persist inspection event cleanly under caller's RLS scope in free Amplify Postgres DB
    const db = userBackendClient(user.jwt);
    await db.from("run_events").insert({
      owner_id: user.id,
      event_key: `ergo-bridge-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      event_kind: "reflection",
      skill: skillLabel,
      phase_id: roleLabel,
      signal: null,
      delta: null,
      summary: `Live Bedrock Ergo (${roleLabel}): ${prompt.trim().slice(0, 110)}`,
      source: "bedrock-ergo",
      payload: { model_id: modelId, usage: out.usage ?? null, reply_preview: reply.slice(0, 1500) },
    });

    res.json({
      ok: true,
      provider: "amazon-bedrock",
      model_id: modelId,
      region: process.env.BEDROCK_REGION || "us-east-1",
      role: roleLabel,
      reply,
      usage: out.usage ?? null,
    });
  } catch (err) {
    console.error("Bedrock Ergo invoke failed:", err);
    const awsCode = err && typeof err === "object" && "name" in err ? String((err as { name?: unknown }).name) : "BedrockError";
    res.status(502).json({
      error:
        awsCode === "AccessDeniedException"
          ? "Amazon Bedrock Ergo 1.0 (us.amazon.ergo-1.0) is not yet enabled on this AWS account (AccessDeniedException)."
          : "Amazon Bedrock Ergo invocation failed. Confirm the model is active in Bedrock and accessible from this environment.",
      aws_error_code: awsCode,
    });
  }
});

// Authenticated live summary from free Amplify Postgres DB (RLS-enforced)
app.get("/api/db/summary", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;
  const db = userBackendClient(user.jwt);
  const [ins, ver, exp, evt, sync] = await Promise.all([
    db.from("chamuyo_instances").select("*", { count: "exact", head: true }),
    db.from("skill_versions").select("*", { count: "exact", head: true }),
    db.from("experiments").select("*", { count: "exact", head: true }),
    db.from("run_events").select("*", { count: "exact", head: true }),
    db.from("drive_sync_log").select("*", { count: "exact", head: true }),
  ]);
  res.json({
    ok: true,
    user: user.email ?? user.id,
    counts: {
      instances: ins.count ?? 0,
      versions: ver.count ?? 0,
      experiments: exp.count ?? 0,
      events: evt.count ?? 0,
      sync_logs: sync.count ?? 0,
    },
  });
});

// Authenticated thin HEAD sync download straight from Amplify Postgres DB
app.get("/api/sync-head", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;
  const db = userBackendClient(user.jwt);
  const { data, error } = await db
    .from("skill_versions")
    .select("repo_path,commit_sha,version_tag,kind,content,created_at")
    .order("created_at", { ascending: false })
    .limit(400);
  if (error) {
    res.status(502).json({ error: error.message });
    return;
  }
  const latest = new Map<string, Record<string, unknown>>();
  for (const row of (data as Record<string, unknown>[]) ?? []) {
    const p = String(row.repo_path);
    if (!latest.has(p)) latest.set(p, row);
  }
  const rows = Array.from(latest.values());
  const headSha = createHash("sha256")
    .update(rows.map((r) => String(r.commit_sha)).sort().join("|"))
    .digest("hex")
    .slice(0, 16);
  res.json({
    schema: "chamuyo.sync_head.v1",
    generated_at: new Date().toISOString(),
    source: "amplify-db",
    head_sha: headSha,
    skills: rows.filter((r) => r.kind === "skill"),
    phases: rows.filter((r) => r.kind === "phase"),
    contracts: rows.filter((r) => r.kind === "contract" || r.kind === "fleet"),
    assets: rows.filter((r) => ["kit", "reference", "rubric", "matrix", "script"].includes(String(r.kind))),
  });
});

// Authenticated detached experiment staging & tamper verification
app.post("/api/experiments/stage", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;
  const spec = req.body as Record<string, unknown>;
  if (spec?.schema !== "chamuyador.detached_experiment.v1" || typeof spec.spec_sha256 !== "string" || typeof spec.experiment_id !== "string") {
    res.status(400).json({ error: "Invalid detached experiment spec payload." });
    return;
  }
  const recomputed = canonicalSha256(spec, "spec_sha256");
  if (recomputed !== spec.spec_sha256) {
    res.status(400).json({ error: "spec_sha256 digest mismatch — refusing tampered spec." });
    return;
  }
  try {
    resolvedErgoModelId((spec.model_policy as { model_id?: string } | undefined)?.model_id);
  } catch (err) {
    res.status(400).json({ error: err instanceof Error ? err.message : "Model policy rejected." });
    return;
  }
  const db = userBackendClient(user.jwt);
  const { error } = await db.from("experiments").upsert(
    {
      owner_id: user.id,
      experiment_id: String(spec.experiment_id),
      spec_sha256: String(spec.spec_sha256),
      skill: String(spec.skill ?? "comic-pages"),
      model_id: String((spec.model_policy as { model_id?: string } | undefined)?.model_id ?? "us.amazon.ergo-1.0"),
      region: String((spec.model_policy as { region?: string } | undefined)?.region ?? "us-east-1"),
      target_runtime: String(spec.target_runtime ?? "bedrock-ergo-us-east-1"),
      search_strategy: String((spec.optimizer as { search_strategy?: string } | undefined)?.search_strategy ?? "tpe"),
      objective_mode: String((spec.optimizer as { objective_mode?: string } | undefined)?.objective_mode ?? "pareto"),
      status: "pending",
      provenance: "amplify-bridge",
      spec_json: spec,
    },
    { onConflict: "owner_id,experiment_id" }
  );
  if (error) {
    res.status(502).json({ error: error.message });
    return;
  }
  res.json({ ok: true, experiment_id: spec.experiment_id, verified_sha256: recomputed });
});

// Authenticated user opinions / ideas / phase suggestions (persisted in Amplify Postgres)
app.get("/api/opinions", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;
  const db = userBackendClient(user.jwt);
  const { data, error } = await db
    .from("user_opinions")
    .select("id,skill,kind,body,resolved,created_at")
    .order("created_at", { ascending: false })
    .limit(100);
  if (error) {
    res.status(502).json({ error: error.message });
    return;
  }
  res.json({ ok: true, opinions: data ?? [] });
});

app.post("/api/opinions", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;
  const { skill, kind, body } = (req.body ?? {}) as { skill?: unknown; kind?: unknown; body?: unknown };
  if (typeof body !== "string" || body.trim().length < 2 || body.length > 2000) {
    res.status(400).json({ error: "Provide an opinion body between 2 and 2,000 characters." });
    return;
  }
  const safeKind = ["idea", "opinion", "suggestion", "phase-change"].includes(String(kind)) ? String(kind) : "idea";
  const db = userBackendClient(user.jwt);
  const { data, error } = await db
    .from("user_opinions")
    .insert({
      owner_id: user.id,
      skill: typeof skill === "string" && skill.trim() ? skill.trim().slice(0, 64) : "chamuyo",
      kind: safeKind,
      body: body.trim(),
    })
    .select("id,skill,kind,body,resolved,created_at")
    .single();
  if (error) {
    res.status(502).json({ error: error.message });
    return;
  }
  res.json({ ok: true, opinion: data });
});

// Authenticated lab milestone & model-shift events (persisted in Amplify Postgres)
app.get("/api/lab-events", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;
  const db = userBackendClient(user.jwt);
  const { data, error } = await db
    .from("lab_events")
    .select("id,event_date,kind,title,detail,created_at")
    .order("event_date", { ascending: false })
    .limit(100);
  if (error) {
    res.status(502).json({ error: error.message });
    return;
  }
  res.json({ ok: true, events: data ?? [] });
});

app.post("/api/lab-events", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;
  const { event_date, kind, title, detail } = (req.body ?? {}) as {
    event_date?: unknown;
    kind?: unknown;
    title?: unknown;
    detail?: unknown;
  };
  if (typeof title !== "string" || title.trim().length < 2 || title.length > 200) {
    res.status(400).json({ error: "Provide an event title between 2 and 200 characters." });
    return;
  }
  const safeKind = ["model-shift", "infra", "catalog", "milestone"].includes(String(kind)) ? String(kind) : "milestone";
  const db = userBackendClient(user.jwt);
  const { data, error } = await db
    .from("lab_events")
    .insert({
      owner_id: user.id,
      event_date: typeof event_date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(event_date) ? event_date : new Date().toISOString().slice(0, 10),
      kind: safeKind,
      title: title.trim(),
      detail: typeof detail === "string" ? detail.trim().slice(0, 1000) : "",
    })
    .select("id,event_date,kind,title,detail,created_at")
    .single();
  if (error) {
    res.status(502).json({ error: error.message });
    return;
  }
  res.json({ ok: true, event: data });
});

// Plug in ANY external or Chamuyo skill: read its declared opinion first, then repair & enhance toward its taste
app.post("/api/skills/analyze-external", async (req, res) => {
  const user = await requireAuth(req, res);
  if (!user) return;

  const { name, skill_md, sample_output } = (req.body ?? {}) as {
    name?: unknown;
    skill_md?: unknown;
    sample_output?: unknown;
  };
  if (typeof skill_md !== "string" || skill_md.trim().length < 20 || skill_md.length > 16000) {
    res.status(400).json({ error: "Provide skill_md between 20 and 16,000 characters." });
    return;
  }

  let modelId: string;
  try {
    modelId = resolvedErgoModelId(process.env.BEDROCK_MODEL_ID);
  } catch (err) {
    res.status(400).json({ error: err instanceof Error ? err.message : "Invalid Ergo model policy." });
    return;
  }

  const skillName = typeof name === "string" && name.trim() ? name.trim().slice(0, 64) : "external-skill";
  const sampleText = typeof sample_output === "string" ? sample_output.trim() : "";
  const sampleFriction = sampleText ? chatFrictionGate(sampleText) : null;
  const sampleGuards = sampleText ? artifactGuardCheck(sampleText) : null;

  try {
    const cmd = new ConverseCommand({
      modelId,
      system: [
        {
          text: "You are Chamuyador's Opinion-Driven Repair & Enhancement Engine powered by Amazon Ergo 1.0. Never start from a blank generic rubric: first extract the plugged-in skill's own taste, creative intent, and non-goals, then propose concrete surgical repairs and enhancements that sharpen THAT skill's opinion while killing AI slop and bloat.",
        },
      ],
      messages: [
        {
          role: "user",
          content: [
            {
              text: [
                `Skill name: ${skillName}`,
                `\n<skill_markdown>\n${skill_md.trim().slice(0, 10000)}\n</skill_markdown>`,
                sampleText ? `\n<sample_output>\n${sampleText.slice(0, 3000)}\n</sample_output>` : "",
                "\nReturn a concise 3-part response: (1) Extracted Skill Opinion & Taste, (2) Concrete Repairs (bloat, blind spots, AI-slop leaks), (3) Upgraded <=85-word v9.1 Delta Card (`Fix up front` / `Research` / `Taste`).",
              ].join("\n"),
            },
          ],
        },
      ],
      inferenceConfig: { maxTokens: 1100, temperature: 0.2 },
    });
    const out = await getBedrockClient().send(cmd);
    const analysis = (out.output?.message?.content ?? [])
      .map((b) => ("text" in b && typeof b.text === "string" ? b.text : ""))
      .join("")
      .trim();

    const db = userBackendClient(user.jwt);
    await db.from("run_events").insert({
      owner_id: user.id,
      event_key: `plug-skill-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      event_kind: "reflection",
      skill: skillName,
      phase_id: "opinion-driven-repair",
      signal: null,
      delta: null,
      summary: `Opinion-driven repair & enhancement for plugged-in skill '${skillName}'`,
      source: "strands-bedrock-ergo",
      payload: { model_id: modelId, sample_friction: sampleFriction, sample_guards: sampleGuards, analysis_preview: analysis.slice(0, 1500) },
    });

    res.json({
      ok: true,
      skill: skillName,
      model_id: modelId,
      sample_friction: sampleFriction,
      sample_artifact_guards: sampleGuards,
      analysis,
      usage: out.usage ?? null,
    });
  } catch (err) {
    console.error("External skill analysis failed:", err);
    const awsCode = err && typeof err === "object" && "name" in err ? String((err as { name?: unknown }).name) : "BedrockError";
    res.status(502).json({
      error:
        awsCode === "AccessDeniedException"
          ? "Amazon Bedrock Ergo 1.0 (us.amazon.ergo-1.0) is not yet enabled on this AWS account (AccessDeniedException)."
          : "Bedrock Ergo opinion-driven skill analysis failed.",
      aws_error_code: awsCode,
    });
  }
});

const port = Number(process.env.PORT || 3000);
const host = process.env.HOST || "0.0.0.0";
app.listen(port, host, () => {
  console.log(`Chamuyador Amplify binding bridge listening on http://${host}:${port}`);
});
