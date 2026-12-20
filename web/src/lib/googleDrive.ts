/**
 * Direct Google Drive REST v3 integration (`drive.file` scope).
 *
 * Security & format guardrails:
 *  - Uses the user's own Google OAuth Client ID (stored only in browser localStorage; zero hardcoded secrets).
 *  - Strictly rejects proprietary Google Docs MIME types (`application/vnd.google-apps.document`) and `.docx` files.
 *  - Uploads plain UTF-8 bytes with explicit MIME (`application/json` or `application/octet-stream` for `.md`/`.txt`).
 */

const DRIVE_API = "https://www.googleapis.com/drive/v3";
const DRIVE_UPLOAD = "https://www.googleapis.com/upload/drive/v3";
const FOLDER_MIME = "application/vnd.google-apps.folder";
const BANNED_MIME_PREFIX = "application/vnd.google-apps.";
const LS_CLIENT_ID = "chamuyador.gdrive.client_id";

export const BUS_SUBFOLDERS = [
  "bus/pack",
  "bus/pack/history",
  "bus/inbox/batch",
  "bus/inbox/bedrock_ergo_batch",
  "bus/outbox/results",
  "bus/outbox/radar",
  "bus/memory",
  "bus/snapshots",
  "data/flow",
  "data/memory",
  "data/runs",
  "baselines",
  "records",
] as const;

export interface DriveFileSummary {
  id: string;
  name: string;
  mimeType: string;
  modifiedTime?: string;
  size?: string;
  parents?: string[];
  content?: string;
  folderPath?: string;
}

export function getSavedGoogleClientId(): string {
  try {
    return localStorage.getItem(LS_CLIENT_ID) ?? "";
  } catch {
    return "";
  }
}

export function saveGoogleClientId(clientId: string): void {
  try {
    localStorage.setItem(LS_CLIENT_ID, clientId.trim());
  } catch {
    // ignore storage errors
  }
}

/** Reject proprietary auto-converted Google Docs or `.docx` files immediately. */
export function assertPlainDriveFile(name: string, mimeType: string): void {
  if (mimeType.startsWith(BANNED_MIME_PREFIX) && mimeType !== FOLDER_MIME) {
    throw new Error(`TIER1_GOOGLE_DOC_FORMAT_DEFECT: Refused Google Doc '${name}' (${mimeType}).`);
  }
  if (/\.(docx|doc)$/i.test(name) || name.startsWith("DEFECT_GDOC_")) {
    throw new Error(`TIER1_GOOGLE_DOC_FORMAT_DEFECT: Refused legacy document '${name}'.`);
  }
}

export function extractDriveFileId(urlOrId: string): string | null {
  const raw = (urlOrId || "").trim();
  if (!raw) return null;
  const fromPath = raw.match(/\/(?:d|file\/d|folders)\/([A-Za-z0-9_-]{12,})/);
  if (fromPath) return fromPath[1];
  const fromQuery = raw.match(/[?&]id=([A-Za-z0-9_-]{12,})/);
  if (fromQuery) return fromQuery[1];
  if (/^[A-Za-z0-9_-]{12,}$/.test(raw)) return raw;
  return null;
}

export async function fetchDriveSkillFile(
  token: string,
  fileId: string
): Promise<{ id: string; name: string; mimeType: string; content: string }> {
  const metaResp = await fetch(
    `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(fileId)}?fields=id,name,mimeType`,
    { headers: { Authorization: `Bearer ${token}` } }
  );
  if (!metaResp.ok) throw new Error(`Drive metadata lookup failed (HTTP ${metaResp.status})`);
  const meta = (await metaResp.json()) as { id: string; name: string; mimeType: string };
  const isGoogleDoc = meta.mimeType === "application/vnd.google-apps.document";
  const contentUrl = isGoogleDoc
    ? `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(fileId)}/export?mimeType=text/plain`
    : `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(fileId)}?alt=media`;
  const bodyResp = await fetch(contentUrl, { headers: { Authorization: `Bearer ${token}` } });
  if (!bodyResp.ok) throw new Error(`Drive file read failed (HTTP ${bodyResp.status})`);
  const content = await bodyResp.text();
  return { id: meta.id, name: meta.name, mimeType: meta.mimeType, content };
}

/** Launch Google Identity OAuth 2.0 token popup (zero client secret needed in browser). */
export function requestDriveAccessToken(clientId: string): Promise<string> {
  if (!clientId.trim()) {
    return Promise.reject(new Error("Enter your Google OAuth Web Client ID first (scope: drive.file)."));
  }
  const redirect = `${window.location.origin}${window.location.pathname}`;
  const state = crypto.randomUUID();
  const params = new URLSearchParams({
    client_id: clientId.trim(),
    redirect_uri: redirect,
    response_type: "token",
    scope: "https://www.googleapis.com/auth/drive.file",
    include_granted_scopes: "true",
    state,
    prompt: "consent",
  });
  const url = `https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`;

  return new Promise((resolve, reject) => {
    const popup = window.open(url, "chamuyador_gdrive_oauth", "width=520,height=640");
    if (!popup) {
      reject(new Error("Popup blocked — allow popups for Google Drive sign-in."));
      return;
    }
    const timer = window.setInterval(() => {
      if (popup.closed) {
        window.clearInterval(timer);
        reject(new Error("Google Drive sign-in window was closed."));
        return;
      }
      try {
        if (popup.location.origin === window.location.origin && popup.location.hash) {
          const hashParams = new URLSearchParams(popup.location.hash.slice(1));
          const token = hashParams.get("access_token");
          const err = hashParams.get("error");
          const returnedState = hashParams.get("state");
          popup.close();
          window.clearInterval(timer);
          if (err) reject(new Error(`Google OAuth error: ${err}`));
          else if (returnedState !== state) reject(new Error("OAuth state mismatch."));
          else if (token) resolve(token);
          else reject(new Error("No access token returned."));
        }
      } catch {
        // Cross-origin until redirect returns to same origin
      }
    }, 250);
  });
}

async function driveFetch(token: string, path: string, init?: RequestInit): Promise<Response> {
  const res = await fetch(`${DRIVE_API}${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    throw new Error(`Google Drive HTTP ${res.status}: ${await res.text()}`);
  }
  return res;
}

export async function findOrCreateFolder(token: string, name: string, parentId?: string): Promise<string> {
  const parentClause = parentId ? ` and '${parentId}' in parents` : " and 'root' in parents";
  const q = encodeURIComponent(`name = '${name.replace(/'/g, "\\'")}' and mimeType = '${FOLDER_MIME}' and trashed = false${parentClause}`);
  const listRes = await driveFetch(token, `/files?q=${q}&fields=files(id,name)&pageSize=1`);
  const listData = (await listRes.json()) as { files?: { id: string }[] };
  if (listData.files?.[0]?.id) return listData.files[0].id;

  const createRes = await driveFetch(token, "/files", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name,
      mimeType: FOLDER_MIME,
      ...(parentId ? { parents: [parentId] } : {}),
    }),
  });
  const created = (await createRes.json()) as { id: string };
  return created.id;
}

export async function ensureChamuyoSourceFolder(token: string): Promise<string> {
  return findOrCreateFolder(token, "chamuyo");
}

export async function ensureChamuyoBusTree(token: string): Promise<{ rootId: string; sourceId: string; folders: Record<string, string> }> {
  const sourceId = await ensureChamuyoSourceFolder(token);
  const rootId = await findOrCreateFolder(token, "chamuyazos");
  const folders: Record<string, string> = { "": rootId };
  for (const rel of BUS_SUBFOLDERS) {
    const parts = rel.split("/");
    let curPath = "";
    let parentId = rootId;
    for (const part of parts) {
      curPath = curPath ? `${curPath}/${part}` : part;
      if (!folders[curPath]) {
        folders[curPath] = await findOrCreateFolder(token, part, parentId);
      }
      parentId = folders[curPath];
    }
  }
  return { rootId, sourceId, folders };
}

export async function uploadPlainFile(
  token: string,
  folderId: string,
  name: string,
  content: string,
  isJson = name.endsWith(".json")
): Promise<DriveFileSummary> {
  const uploadMime = isJson ? "application/json" : "application/octet-stream";
  assertPlainDriveFile(name, uploadMime);

  // Check if file exists in folder so updates keep Drive tidy
  const q = encodeURIComponent(`name = '${name.replace(/'/g, "\\'")}' and '${folderId}' in parents and trashed = false`);
  const foundRes = await driveFetch(token, `/files?q=${q}&fields=files(id)&pageSize=1`);
  const found = (await foundRes.json()) as { files?: { id: string }[] };
  const existingId = found.files?.[0]?.id;

  const boundary = `chamuyador_${crypto.randomUUID().replace(/-/g, "")}`;
  const metadata = existingId ? { name } : { name, parents: [folderId] };
  const body =
    `--${boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(metadata)}\r\n` +
    `--${boundary}\r\nContent-Type: ${uploadMime}\r\n\r\n${content}\r\n--${boundary}--`;

  const endpoint = existingId
    ? `${DRIVE_UPLOAD}/files/${existingId}?uploadType=multipart&fields=id,name,mimeType,modifiedTime,size`
    : `${DRIVE_UPLOAD}/files?uploadType=multipart&fields=id,name,mimeType,modifiedTime,size`;

  const res = await fetch(endpoint, {
    method: existingId ? "PATCH" : "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": `multipart/related; boundary=${boundary}`,
    },
    body,
  });
  if (!res.ok) throw new Error(`Drive upload failed HTTP ${res.status}: ${await res.text()}`);
  const saved = (await res.json()) as DriveFileSummary;
  assertPlainDriveFile(saved.name, saved.mimeType);
  return saved;
}

export async function pullBusFiles(token: string): Promise<{ rootId: string; files: DriveFileSummary[]; rejected: string[] }> {
  const { rootId, folders } = await ensureChamuyoBusTree(token);
  const files: DriveFileSummary[] = [];
  const rejected: string[] = [];

  for (const [rel, fid] of Object.entries(folders)) {
    const q = encodeURIComponent(`'${fid}' in parents and mimeType != '${FOLDER_MIME}' and trashed = false`);
    const listRes = await driveFetch(token, `/files?q=${q}&fields=files(id,name,mimeType,modifiedTime,size)&pageSize=100`);
    const listData = (await listRes.json()) as { files?: DriveFileSummary[] };
    for (const f of listData.files ?? []) {
      try {
        assertPlainDriveFile(f.name, f.mimeType);
      } catch (err) {
        rejected.push(err instanceof Error ? err.message : f.name);
        continue;
      }
      const dlRes = await driveFetch(token, `/files/${f.id}?alt=media`);
      const content = await dlRes.text();
      files.push({ ...f, content, folderPath: rel || "root" });
    }
  }
  return { rootId, files, rejected };
}

/**
 * Pull nested per-model baseline folders (`baselines/2026-12-20_*`) and full-fidelity
 * run folders (`records/2026-12-20_run-*`) from Drive for lossless Amplify DB backup.
 * Text/JSON/MD files are downloaded verbatim; binary media assets (.mp4/.mp3/.jpg/.webp)
 * are indexed by metadata + Drive ID so large binaries never hit browser memory limits.
 */
export async function pullBaselinesAndRecordsFromDrive(
  token: string
): Promise<{ rootId: string; baselineFolders: DriveFileSummary[]; recordFolders: DriveFileSummary[]; files: DriveFileSummary[] }> {
  const { rootId, folders } = await ensureChamuyoBusTree(token);
  const files: DriveFileSummary[] = [];
  const baselineFolders: DriveFileSummary[] = [];
  const recordFolders: DriveFileSummary[] = [];

  async function scanNested(parentId: string, prefix: string, collector: DriveFileSummary[]): Promise<void> {
    const qSub = encodeURIComponent(`'${parentId}' in parents and mimeType = '${FOLDER_MIME}' and trashed = false`);
    const subRes = await driveFetch(token, `/files?q=${qSub}&fields=files(id,name,mimeType,modifiedTime)&pageSize=100`);
    const subData = (await subRes.json()) as { files?: DriveFileSummary[] };
    for (const sub of subData.files ?? []) {
      collector.push({ ...sub, folderPath: `${prefix}/${sub.name}` });
      const qFiles = encodeURIComponent(`'${sub.id}' in parents and mimeType != '${FOLDER_MIME}' and trashed = false`);
      const fRes = await driveFetch(token, `/files?q=${qFiles}&fields=files(id,name,mimeType,modifiedTime,size)&pageSize=100`);
      const fData = (await fRes.json()) as { files?: DriveFileSummary[] };
      for (const f of fData.files ?? []) {
        const isTextual = /\.(json|jsonl|md|txt|py)$/i.test(f.name);
        let content: string | undefined;
        if (isTextual) {
          const dlRes = await driveFetch(token, `/files/${f.id}?alt=media`);
          content = await dlRes.text();
        }
        files.push({ ...f, content, folderPath: `${prefix}/${sub.name}` });
      }
    }
  }

  if (folders["baselines"]) await scanNested(folders["baselines"], "baselines", baselineFolders);
  if (folders["records"]) await scanNested(folders["records"], "records", recordFolders);
  return { rootId, baselineFolders, recordFolders, files };
}
