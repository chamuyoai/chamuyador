export interface LabEvent {
  id: string;
  date: string;
  kind: "model-shift" | "infra" | "catalog" | "milestone";
  title: string;
  detail: string;
}

const STORAGE_KEY = "chamuyador.lab_events.v1";

export const DEFAULT_LAB_EVENTS: LabEvent[] = [
  {
    id: "evt-v9-delta-cut",
    date: "2026-12-19",
    kind: "milestone",
    title: "v9.1 Delta Cards: 96.6% cut (29,785w → ~60w/card)",
    detail: "Assume a smart model, zero hand-holding: Fix up front + Research + Taste. Harsh validator jumped 31.3 → 100.0.",
  },
  {
    id: "evt-velvet-bone",
    date: "2026-12-19",
    kind: "milestone",
    title: "Proof run: 'Velvet & Bone' 30-page graphic novel",
    detail: "Parallel 6-page image waves locked to keyframes — 30/30 real illustrated pages, zero stubs, zero context leak.",
  },
  {
    id: "evt-neon-access",
    date: "2026-12-19",
    kind: "model-shift",
    title: "Got access to Gemini Neon (after Hydrogen → Helium)",
    detail: "Unlocked sharp Turn-1 craft critique & regional nuance; Chamuyo = Fast Thinker, Chamuyador = Shower-Thought Engine.",
  },
  {
    id: "evt-oss-pivot",
    date: "2026-12-19",
    kind: "catalog",
    title: "OSS pivot: bass-practice (Lyria) + regional-es-en",
    detail: "Replaced AI song gen with human bass practice + non-1-to-1 regional Spanish↔English; Amplify Production + Bedrock Ergo live.",
  },
];

export function loadLabEvents(): LabEvent[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_LAB_EVENTS;
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : DEFAULT_LAB_EVENTS;
  } catch {
    return DEFAULT_LAB_EVENTS;
  }
}

export function addLabEvent(
  current: LabEvent[],
  input: { date: string; kind: LabEvent["kind"]; title: string; detail: string }
): LabEvent[] {
  const title = input.title.trim();
  if (!title) return current;
  const entry: LabEvent = {
    id: `evt-${Date.now().toString(36)}`,
    date: input.date || new Date().toISOString().slice(0, 10),
    kind: input.kind,
    title,
    detail: input.detail.trim() || "Logged experiment milestone.",
  };
  const next = [entry, ...current];
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  } catch {
    // Ignore quota errors
  }
  return next;
}
