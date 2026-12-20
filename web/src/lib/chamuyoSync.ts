import { sha256Hex } from "./detached";
import type { Snapshot } from "./types";
import type { DbVersionRow } from "./amplifyDb";

export interface ChamuyoSyncBundle {
  schema: "chamuyo.sync_head.v1";
  generated_at: string;
  source: "amplify-db" | "snapshot-fallback";
  version: string;
  head_sha: string;
  note: string;
  skills: { repo_path: string; commit_sha: string; version_tag: string; content: string }[];
  phases: { repo_path: string; commit_sha: string; version_tag: string; content: string }[];
  contracts: { repo_path: string; commit_sha: string; version_tag: string; content: string }[];
  assets: { repo_path: string; kind: string; commit_sha: string; version_tag: string; content: string }[];
}

/**
 * Build a slim latest-head download bundle for the thin `chamuyo/` execution layer.
 * Includes every active skill, phase, contract, kit, rubric, matrix, script & reference asset
 * while keeping deep multi-year logs, failures & history inside the free Amplify Postgres DB.
 */
export async function buildChamuyoDownloadSync(
  versions: DbVersionRow[],
  fallbackSnapshot: Snapshot
): Promise<ChamuyoSyncBundle> {
  if (versions.length === 0) {
    const skills = fallbackSnapshot.catalog.skills.map((s) => ({
      repo_path: `chamuyo/skills/${s.name}/SKILL.md`,
      commit_sha: "snapshot",
      version_tag: s.version,
      content: s.skill_md,
    }));
    const phases = fallbackSnapshot.catalog.phases.map((p) => ({
      repo_path: `chamuyo/shared/phases/${p.id}.md`,
      commit_sha: "snapshot",
      version_tag: fallbackSnapshot.version,
      content: p.body,
    }));
    const contracts = [
      { repo_path: "chamuyo/SKILL.md", commit_sha: "snapshot", version_tag: fallbackSnapshot.version, content: fallbackSnapshot.catalog.core.skill_md },
      ...fallbackSnapshot.catalog.contracts
        .filter((c) => c.content)
        .map((c) => ({
          repo_path: c.repo_path ?? `chamuyo/shared/${c.name}`,
          commit_sha: c.sha256 ?? "snapshot",
          version_tag: fallbackSnapshot.version,
          content: c.content as string,
        })),
    ];
    const assets: ChamuyoSyncBundle["assets"] = [];
    for (const s of fallbackSnapshot.catalog.skills) {
      for (const k of s.kits) {
        assets.push({ repo_path: k.repo_path ?? `chamuyo/skills/${s.name}/kits/${k.name}`, kind: "kit", commit_sha: k.sha256 ?? "snapshot", version_tag: s.version, content: k.content });
      }
      for (const r of s.refs) {
        if (r.content) {
          assets.push({ repo_path: r.repo_path ?? `chamuyo/skills/${s.name}/${r.path}`, kind: r.kind ?? "reference", commit_sha: r.sha256 ?? "snapshot", version_tag: s.version, content: r.content });
        }
      }
      assets.push({
        repo_path: `chamuyo/skills/${s.name}/taste-matrix.json`,
        kind: "matrix",
        commit_sha: "snapshot",
        version_tag: s.version,
        content: JSON.stringify({ skill: s.name, version: s.version, category: s.category, knobs: s.knobs }, null, 2) + "\n",
      });
      if (s.rubric_md) {
        assets.push({ repo_path: `chamuyo/shared/rubrics/${s.name}.md`, kind: "rubric", commit_sha: "snapshot", version_tag: s.version, content: s.rubric_md });
      }
    }
    const headSha = (await sha256Hex(skills.map((s) => s.repo_path).concat(assets.map((a) => a.repo_path)).sort().join("|"))).slice(0, 16);
    return {
      schema: "chamuyo.sync_head.v1",
      generated_at: new Date().toISOString(),
      source: "snapshot-fallback",
      version: fallbackSnapshot.version,
      head_sha: headSha,
      note: "Slim latest-head sync bundle with all active skills, phases, contracts, kits & references.",
      skills,
      phases,
      contracts,
      assets,
    };
  }

  const latestByPath = new Map<string, DbVersionRow>();
  for (const row of versions) {
    const prev = latestByPath.get(row.repo_path);
    if (!prev || (row.created_at ?? "") > (prev.created_at ?? "")) {
      latestByPath.set(row.repo_path, row);
    }
  }
  const latest = Array.from(latestByPath.values());
  const headSha = (await sha256Hex(latest.map((r) => r.commit_sha).sort().join("|"))).slice(0, 16);
  const toBase = (r: DbVersionRow) => ({ repo_path: r.repo_path, commit_sha: r.commit_sha, version_tag: r.version_tag, content: r.content });

  return {
    schema: "chamuyo.sync_head.v1",
    generated_at: new Date().toISOString(),
    source: "amplify-db",
    version: fallbackSnapshot.version,
    head_sha: headSha,
    note: "Slim latest-head sync bundle downloaded from free Amplify Gen 3 Postgres DB.",
    skills: latest.filter((r) => r.kind === "skill").map(toBase),
    phases: latest.filter((r) => r.kind === "phase").map(toBase),
    contracts: latest.filter((r) => r.kind === "contract" || r.kind === "fleet").map(toBase),
    assets: latest
      .filter((r) => r.kind === "kit" || r.kind === "reference" || r.kind === "rubric" || r.kind === "matrix" || r.kind === "script")
      .map((r) => ({ ...toBase(r), kind: r.kind })),
  };
}

export function triggerJsonDownload(filename: string, payload: unknown): void {
  const blob = new Blob([JSON.stringify(payload, null, 2) + "\n"], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
