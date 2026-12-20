import type { DetachedResultBundle, DetachedSpec } from "./types";

export const ALLOWED_ERGO_PROFILES = ["us.amazon.ergo-1.0", "global.amazon.ergo-1.0"] as const;

export function assertErgoModelId(modelId: string): "us.amazon.ergo-1.0" | "global.amazon.ergo-1.0" {
  const clean = modelId.trim();
  if (clean === "amazon.ergo-1.0") {
    throw new Error("Bare 'amazon.ergo-1.0' fails on Bedrock (HTTP 400). Select 'us.amazon.ergo-1.0' or 'global.amazon.ergo-1.0'.");
  }
  if (!ALLOWED_ERGO_PROFILES.includes(clean as (typeof ALLOWED_ERGO_PROFILES)[number])) {
    throw new Error(`Model '${clean}' violates Chamuyador policy (Amazon Bedrock + Amazon Ergo 1.0 only).`);
  }
  return clean as "us.amazon.ergo-1.0" | "global.amazon.ergo-1.0";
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

export function canonicalJsonForDigest(payload: Record<string, unknown>, excludeKey = "spec_sha256"): string {
  const clone: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(payload)) {
    if (k !== excludeKey) clone[k] = v;
  }
  return JSON.stringify(sortKeysDeep(clone));
}

export async function sha256Hex(input: string): Promise<string> {
  const bytes = new TextEncoder().encode(input);
  const buf = await globalThis.crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export async function signDetachedSpec(
  draft: Omit<DetachedSpec, "spec_sha256">
): Promise<DetachedSpec> {
  const canonical = canonicalJsonForDigest(draft as unknown as Record<string, unknown>, "spec_sha256");
  const digest = await sha256Hex(canonical);
  return { ...draft, spec_sha256: digest };
}

export async function verifyResultBundle(
  bundle: DetachedResultBundle,
  expectedSpecSha?: string
): Promise<{ valid: boolean; reason: string }> {
  if (bundle.schema !== "chamuyador.detached_result.v1") {
    return { valid: false, reason: "Unexpected bundle schema (expected chamuyador.detached_result.v1)." };
  }
  if (!bundle.spec_sha256 || !bundle.experiment_id) {
    return { valid: false, reason: "Missing experiment_id or spec_sha256 binding." };
  }
  if (expectedSpecSha && bundle.spec_sha256 !== expectedSpecSha) {
    return { valid: false, reason: "spec_sha256 does not match the queued experiment spec." };
  }
  if (bundle.result_sha256) {
    const canonical = canonicalJsonForDigest(bundle as unknown as Record<string, unknown>, "result_sha256");
    const recomputed = await sha256Hex(canonical);
    if (recomputed !== bundle.result_sha256) {
      return { valid: false, reason: "result_sha256 tamper check failed — bundle bytes were altered." };
    }
  }
  return { valid: true, reason: "Canonical SHA-256 binding verified." };
}

export function buildCliCommand(spec: DetachedSpec): string {
  const file = `${spec.experiment_id}.json`;
  const env = spec.model_policy ? `AWS_REGION=${spec.model_policy.region} CHAMUYADOR_ERGO_MODEL_ID=${spec.model_policy.model_id} ` : "";
  return `cd chamuyador/runner && ${env}.venv/bin/python -m chamuyador.cli run-detached ../detached/${file} --out-dir ../detached/results`;
}

export function buildGhActionSnippet(spec: DetachedSpec): string {
  return `gh workflow run chamuyador-detached.yml -f spec_path=chamuyador/detached/${spec.experiment_id}.json`;
}

export function computeDecayedConfidence(
  confidence: number,
  ageDays: number,
  ttlDays: number
): { effective: number; evicted: boolean } {
  const safeTtl = Math.max(1, ttlDays);
  const eff = confidence * Math.pow(0.5, Math.max(0, ageDays) / safeTtl);
  return { effective: Math.round(eff * 10000) / 10000, evicted: eff < 0.15 };
}
