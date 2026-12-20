export interface UserOpinion {
  id: string;
  skill: string; // "chamuyo" | subskill name | "all"
  kind: "idea" | "opinion" | "suggestion" | "phase-change";
  text: string;
  created_at: string;
  resolved: boolean;
}

const STORAGE_KEY = "chamuyador.user_opinions.v1";

export function loadUserOpinions(): UserOpinion[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveUserOpinions(items: UserOpinion[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Ignore storage quota errors cleanly
  }
}

export function addUserOpinion(
  current: UserOpinion[],
  input: { skill: string; kind: UserOpinion["kind"]; text: string }
): UserOpinion[] {
  const clean = input.text.trim();
  if (!clean) return current;
  const entry: UserOpinion = {
    id: `op-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`,
    skill: input.skill || "chamuyo",
    kind: input.kind,
    text: clean,
    created_at: new Date().toISOString(),
    resolved: false,
  };
  const next = [entry, ...current];
  saveUserOpinions(next);
  return next;
}
