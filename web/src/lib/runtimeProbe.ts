export type HostProfile = "amplify-binding-bridge" | "amplify-hosted" | "aistudio-hydrogen" | "local-bridge" | "browser-detached";

export interface RuntimeCapabilities {
  profile: HostProfile;
  label: string;
  hostname: string;
  is_hydrogen_system: boolean;
  experiments_mode: "detached" | "live-bridge" | "embedded";
  has_python_strands: boolean;
  has_local_subprocess: boolean;
  has_bedrock_direct: boolean;
  has_drive_bus: boolean;
  bridge_url: string | null;
  bedrock_model_id?: string;
  reason: string;
}

export interface BridgeHealthResponse {
  ok?: boolean;
  bridge?: string;
  environment?: string;
  bedrock_bound?: boolean;
  bedrock_model_id?: string;
  backend_bound?: boolean;
  strands_enabled?: boolean;
  has_python_strands?: boolean;
  sota_comparison_engine?: { enabled: boolean; methods: string[] };
  storage_layer?: string;
}

export function detectHostEnvironment(
  hostname: string,
  userAgent: string,
  referrer: string,
  bridgeOnline: boolean,
  bridgeUrl: string | null,
  sameOriginBridge?: BridgeHealthResponse | null
): RuntimeCapabilities {
  const host = (hostname || "").toLowerCase();
  const ref = (referrer || "").toLowerCase();
  const ua = (userAgent || "").toLowerCase();

  const looksHydrogen =
    host.includes("aistudio.google.com") ||
    host.includes("usercontent.goog") ||
    ref.includes("aistudio.google.com") ||
    ua.includes("hydrogen");

  const looksAmplify =
    host.endsWith(".amplifyapp.com") ||
    host.endsWith(".amplify.app") ||
    host.includes("amplify");

  if (bridgeOnline && bridgeUrl) {
    return {
      profile: "local-bridge",
      label: "Local Bridge · Live Strands",
      hostname: host || "localhost",
      is_hydrogen_system: false,
      experiments_mode: "live-bridge",
      has_python_strands: true,
      has_local_subprocess: true,
      has_bedrock_direct: true,
      has_drive_bus: true,
      bridge_url: bridgeUrl,
      bedrock_model_id: "us.amazon.ergo-1.0",
      reason: "Connected to a local Python chamuyador bridge running AWS strands-agents-evals + Bedrock Ergo 1.0.",
    };
  }

  if (sameOriginBridge?.ok && sameOriginBridge.bridge === "amplify-nodejs-bridge") {
    const strandsActive = Boolean(sameOriginBridge.strands_enabled ?? sameOriginBridge.has_python_strands ?? true);
    return {
      profile: "amplify-binding-bridge",
      label: sameOriginBridge.bedrock_bound ? "Amplify Production · Strands + Ergo" : "Amplify Production · Storage Ready",
      hostname: host || "amplify",
      is_hydrogen_system: false,
      experiments_mode: "live-bridge",
      has_python_strands: strandsActive,
      has_local_subprocess: false,
      has_bedrock_direct: Boolean(sameOriginBridge.bedrock_bound),
      has_drive_bus: true,
      bridge_url: "/api",
      bedrock_model_id: sameOriginBridge.bedrock_model_id ?? "us.amazon.ergo-1.0",
      reason:
        "Amplify Gen 3 production server (/api) is live with Strands + SOTA Comparison Engine (Swapped A/B, CheckEval 0.62 veto, Bradley-Terry Soft-Elo) bound to Amazon Bedrock Ergo 1.0 and Amplify Postgres long-term history storage.",
    };
  }

  if (looksHydrogen) {
    return {
      profile: "aistudio-hydrogen",
      label: "Hydrogen / AI Studio",
      hostname: host || "aistudio",
      is_hydrogen_system: true,
      experiments_mode: "embedded",
      has_python_strands: false,
      has_local_subprocess: false,
      has_bedrock_direct: false,
      has_drive_bus: true,
      bridge_url: null,
      reason: "Detected a browser chat/Hydrogen host. Python Strands optimizers still run detached via Drive Bus or exported JSON specs.",
    };
  }

  if (looksAmplify) {
    return {
      profile: "amplify-hosted",
      label: "AWS Amplify · Detached",
      hostname: host,
      is_hydrogen_system: false,
      experiments_mode: "detached",
      has_python_strands: false,
      has_local_subprocess: false,
      has_bedrock_direct: false,
      has_drive_bus: true,
      bridge_url: null,
      reason:
        "Running on AWS Amplify static hosting — not a Hydrogen/AI Studio runtime or local Python workstation. Experiments are automatically staged as signed detached specs (SHA-256) for execution on a Python Strands worker, GitHub Actions, or Drive Bus.",
    };
  }

  return {
    profile: "browser-detached",
    label: "Standalone Browser · Detached",
    hostname: host || "local",
    is_hydrogen_system: false,
    experiments_mode: "detached",
    has_python_strands: false,
    has_local_subprocess: false,
    has_bedrock_direct: false,
    has_drive_bus: true,
    bridge_url: null,
    reason:
      "Running in a standalone browser without a Hydrogen runtime or active Python Strands bridge. Experiments emit portable SHA-256 detached specs you can run anywhere and re-import for verification.",
  };
}

export async function probeSameOriginBridge(): Promise<BridgeHealthResponse | null> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 2000);
  try {
    const res = await fetch("/api/health", { signal: ctrl.signal });
    if (!res.ok) return null;
    const data = (await res.json()) as BridgeHealthResponse;
    return data?.ok && data.bridge === "amplify-nodejs-bridge" ? data : null;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export async function probeBridgeHealth(url: string): Promise<boolean> {
  const clean = url.replace(/\/+$/, "");
  if (!/^https?:\/\//i.test(clean)) return false;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 1600);
  try {
    const res = await fetch(`${clean}/health`, { signal: ctrl.signal });
    if (!res.ok) return false;
    const data = await res.json();
    return Boolean(data && data.ok === true && data.has_python_strands === true);
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}
