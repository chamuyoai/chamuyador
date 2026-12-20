import type { DetachedResultBundle, DetachedSpec } from "./types";

const DB_NAME = "chamuyador_studio_v6";
const LS_SPECS = "chamuyador.detached.specs.v6";
const LS_RESULTS = "chamuyador.detached.results.v6";
const LS_QUEUE = "chamuyador.change_queue.v6";
const LS_DISMISSED = "chamuyador.radar.dismissed.v6";

export interface ChangePacket {
  id: string;
  skill: string;
  title: string;
  rationale: string;
  created_at: string;
  status: "queued" | "ready";
}

function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function writeJson<T>(key: string, val: T): void {
  try {
    localStorage.setItem(key, JSON.stringify(val));
  } catch {
    // ignore storage quota errors
  }
}

function openIdb(): Promise<IDBDatabase | null> {
  if (typeof indexedDB === "undefined") return Promise.resolve(null);
  return new Promise((resolve) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains("specs")) db.createObjectStore("specs", { keyPath: "experiment_id" });
      if (!db.objectStoreNames.contains("results")) db.createObjectStore("results", { keyPath: "experiment_id" });
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => resolve(null);
  });
}

export async function loadDetachedSpecs(seedSpec: DetachedSpec): Promise<DetachedSpec[]> {
  const db = await openIdb();
  if (db) {
    const rows = await new Promise<DetachedSpec[]>((resolve) => {
      const tx = db.transaction("specs", "readonly");
      const req = tx.objectStore("specs").getAll();
      req.onsuccess = () => resolve((req.result as DetachedSpec[]) || []);
      req.onerror = () => resolve([]);
    });
    if (rows.length > 0) return rows.sort((a, b) => b.created_at.localeCompare(a.created_at));
  }
  const ls = readJson<DetachedSpec[]>(LS_SPECS, []);
  return ls.length > 0 ? ls : [seedSpec];
}

export async function saveDetachedSpec(spec: DetachedSpec): Promise<void> {
  const db = await openIdb();
  if (db) {
    await new Promise<void>((resolve) => {
      const tx = db.transaction("specs", "readwrite");
      tx.objectStore("specs").put(spec);
      tx.oncomplete = () => resolve();
      tx.onerror = () => resolve();
    });
  }
  const prev = readJson<DetachedSpec[]>(LS_SPECS, []).filter((s) => s.experiment_id !== spec.experiment_id);
  writeJson(LS_SPECS, [spec, ...prev].slice(0, 30));
}

export async function loadDetachedResults(): Promise<DetachedResultBundle[]> {
  const db = await openIdb();
  if (db) {
    const rows = await new Promise<DetachedResultBundle[]>((resolve) => {
      const tx = db.transaction("results", "readonly");
      const req = tx.objectStore("results").getAll();
      req.onsuccess = () => resolve((req.result as DetachedResultBundle[]) || []);
      req.onerror = () => resolve([]);
    });
    if (rows.length > 0) return rows.sort((a, b) => b.completed_at.localeCompare(a.completed_at));
  }
  return readJson<DetachedResultBundle[]>(LS_RESULTS, []);
}

export async function saveDetachedResult(bundle: DetachedResultBundle): Promise<void> {
  const db = await openIdb();
  if (db) {
    await new Promise<void>((resolve) => {
      const tx = db.transaction("results", "readwrite");
      tx.objectStore("results").put(bundle);
      tx.oncomplete = () => resolve();
      tx.onerror = () => resolve();
    });
  }
  const prev = readJson<DetachedResultBundle[]>(LS_RESULTS, []).filter((r) => r.experiment_id !== bundle.experiment_id);
  writeJson(LS_RESULTS, [bundle, ...prev].slice(0, 30));
}

export function loadChangeQueue(): ChangePacket[] {
  return readJson<ChangePacket[]>(LS_QUEUE, []);
}
export function saveChangeQueue(items: ChangePacket[]): void {
  writeJson(LS_QUEUE, items);
}
export function loadDismissedOpps(): string[] {
  return readJson<string[]>(LS_DISMISSED, []);
}
export function saveDismissedOpps(ids: string[]): void {
  writeJson(LS_DISMISSED, ids);
}
