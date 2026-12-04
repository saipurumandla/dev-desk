const BASE = "/api";

export interface Project {
  id: string;
  name: string;
  description: string;
  collection_name: string;
  created_at: string;
  document_count: number;
  last_indexed_at: string | null;
}

export interface Chunk {
  id: string;
  text: string;
  source: string;
  chunk_idx: number;
  score: number;
  page: number | null;
  source_type: string;
  // code only
  path?: string | null;
  symbol?: string | null;
  kind?: string | null;
  start_line?: number | null;
  end_line?: number | null;
  commit?: string | null;
  language?: string | null;
  connector_id?: string | null;
  // documents
  page_end?: number | null;
  section?: string | null;
}

export async function fetchProjects(): Promise<Project[]> {
  const res = await fetch(`${BASE}/projects`);
  if (!res.ok) throw new Error("failed to fetch projects");
  return res.json();
}

export async function createProject(name: string, description?: string): Promise<Project> {
  const res = await fetch(`${BASE}/projects`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, description }),
  });
  if (!res.ok) throw new Error("failed to create project");
  return res.json();
}

export async function fetchProject(id: string): Promise<Project> {
  const res = await fetch(`${BASE}/projects/${id}`);
  if (!res.ok) throw new Error("project not found");
  return res.json();
}

export type JobStatus = "pending" | "running" | "completed" | "failed";

export interface IngestionJob {
  id: string;
  project_id: string;
  status: JobStatus;
  total_files: number;
  processed_files: number;
  error: string | null;
  started_at: string | null;
  completed_at: string | null;
  pages_total?: number;
  pages_done?: number;
  note?: string | null;
}

export async function uploadFile(projectId: string, file: File): Promise<string> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/projects/${projectId}/ingest`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "upload failed" }));
    throw new Error(err.detail ?? "upload failed");
  }
  const data = await res.json();
  return data.job_id as string;
}

export async function fetchJob(jobId: string): Promise<IngestionJob> {
  const res = await fetch(`${BASE}/projects/jobs/${jobId}`);
  if (!res.ok) throw new Error("job not found");
  return res.json();
}

export async function* streamRetrieve(
  projectId: string,
  query: string,
  topK = 5,
  sourceType?: string
): AsyncGenerator<string> {
  const res = await fetch(`${BASE}/retrieve/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      query,
      collection: projectId,
      top_k: topK,
      ...(sourceType ? { source_type: sourceType } : {}),
    }),
  });
  for await (const msg of readEvents(res)) {
    if (msg.token) yield msg.token as string;
  }
}

// sse: one json per "data:" line, ends at [DONE]
async function* readEvents(res: Response): AsyncGenerator<Record<string, unknown>> {
  if (!res.ok || !res.body) {
    const detail = await res.json().then((d) => d.detail, () => null);
    throw new Error(typeof detail === "string" ? detail : `answer failed (${res.status})`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const lines = buf.split("\n");
    buf = lines.pop() ?? "";
    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      const payload = line.slice(6).trim();
      if (payload === "[DONE]") return;
      let msg: Record<string, unknown>;
      try {
        msg = JSON.parse(payload);
      } catch {
        continue;
      }
      if (msg.error) throw new Error(String(msg.error));
      yield msg;
    }
  }
}

export async function askQuestion(
  projectId: string,
  query: string,
  topK = 5,
  sourceType?: string
): Promise<Chunk[]> {
  const res = await fetch(`${BASE}/retrieve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      query,
      collection: projectId,
      top_k: topK,
      ...(sourceType ? { source_type: sourceType } : {}),
    }),
  });
  if (!res.ok) throw new Error("retrieval failed");
  return res.json();
}

// ── Connectors ──────────────────────────────────────────────────────────────

export type ConnectorType = "github_issues" | "http_log" | "git_repo";

export interface ConnectorConfig {
  id: string;
  project_id: string;
  connector_type: ConnectorType;
  config_json: string;
  poll_interval: number;
  retention_days: number | null;
  is_active: boolean;
  last_polled_at: string | null;
  last_run_status: string | null;
  last_run_error: string | null;
  created_at: string;
}

export interface ArchiveStat {
  connector_id: string;
  count: number;
  oldest: string | null;
  newest: string | null;
}

export async function fetchConnectors(projectId: string): Promise<ConnectorConfig[]> {
  const res = await fetch(`${BASE}/connectors/${projectId}`);
  if (!res.ok) throw new Error("failed to fetch connectors");
  return res.json();
}

export async function createConnector(
  projectId: string,
  data: {
    connector_type: ConnectorType;
    config_json: string;
    poll_interval: number;
    retention_days: number | null;
  }
): Promise<ConnectorConfig> {
  const res = await fetch(`${BASE}/connectors/${projectId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("failed to create connector");
  return res.json();
}

export async function patchConnector(
  projectId: string,
  connectorId: string,
  data: Partial<Pick<ConnectorConfig, "poll_interval" | "retention_days" | "is_active" | "config_json">>
): Promise<ConnectorConfig> {
  const res = await fetch(`${BASE}/connectors/${projectId}/${connectorId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("failed to update connector");
  return res.json();
}

export async function deleteConnector(projectId: string, connectorId: string): Promise<void> {
  const res = await fetch(`${BASE}/connectors/${projectId}/${connectorId}`, { method: "DELETE" });
  if (!res.ok) throw new Error("failed to delete connector");
}

export async function triggerSync(
  projectId: string,
  connectorId: string
): Promise<{ job_id: string; connector_id: string }> {
  const res = await fetch(`${BASE}/connectors/${projectId}/${connectorId}/sync`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("failed to trigger sync");
  return res.json();
}

export async function fetchArchiveStats(projectId: string): Promise<ArchiveStat[]> {
  const res = await fetch(`${BASE}/archive/${projectId}`);
  if (!res.ok) throw new Error("failed to fetch archive stats");
  return res.json();
}

export async function restoreChunk(projectId: string, chunkId: string): Promise<{ restored: boolean; chunks: number }> {
  const res = await fetch(`${BASE}/archive/${projectId}/${chunkId}/restore`, { method: "POST" });
  if (!res.ok) throw new Error("failed to restore chunk");
  return res.json();
}

// activity

export interface Analytics {
  project_id: string;
  total_queries: number;
  avg_latency_ms: number;
  avg_faithfulness: number | null;
  top_sources: { source: string; count: number }[];
  daily_volume: { date: string; count: number }[];
}

export interface HistoryEntry {
  id: string;
  query: string;
  answer: string;
  source_ids: string[];
  latency_ms: number;
  faithfulness_score: number | null;
  created_at: string;
}

export async function fetchAnalytics(projectId: string): Promise<Analytics> {
  const res = await fetch(`${BASE}/analytics/${projectId}`);
  if (!res.ok) throw new Error("failed to load activity");
  return res.json();
}

export async function fetchHistory(projectId: string, limit = 50): Promise<HistoryEntry[]> {
  const res = await fetch(`${BASE}/history/${projectId}?limit=${limit}`);
  if (!res.ok) throw new Error("failed to load history");
  return res.json();
}

// code

export interface CodeLines {
  path: string;
  first_line: number;
  lines: string[];
  start_line: number;
  end_line: number;
}

export async function fetchCodeLines(projectId: string, c: Chunk, context = 8): Promise<CodeLines> {
  const q = new URLSearchParams({ path: c.path ?? "", start: String(c.start_line), end: String(c.end_line), context: String(context) });
  const res = await fetch(`${BASE}/code/${projectId}/${c.connector_id}?${q}`);
  if (!res.ok) throw new Error("could not load the file");
  return res.json();
}

export interface TouchedFile {
  path: string;
  language: string | null;
  connector_id: string;
  symbols: { symbol: string; kind: string; start_line: number; end_line: number }[];
}

export interface LinkedCommit {
  sha: string;
  kind: "fixes" | "mentions";
  subject: string;
  author: string;
  committed_at: string;
  repo: string;
  files: TouchedFile[];
}

export async function fetchRelated(projectId: string, issue: number): Promise<LinkedCommit[]> {
  const res = await fetch(`${BASE}/related/${projectId}/issues/${issue}`);
  if (!res.ok) throw new Error("could not load related changes");
  return res.json();
}

export interface SymbolHit {
  symbol: string;
  kind: string;
  path: string;
  start_line: number;
  end_line: number;
  language: string | null;
  connector_id: string | null;
  match: "exact" | "prefix" | "contains" | "similar";
}

export async function searchSymbols(projectId: string, q: string): Promise<SymbolHit[]> {
  const res = await fetch(`${BASE}/symbols/${projectId}?${new URLSearchParams({ q, limit: "20" })}`);
  if (!res.ok) throw new Error("symbol search failed");
  return res.json();
}

// whole document

export interface DocPlan {
  mode: "whole" | "parts";
  parts: number;
  pages: number;
  tokens: number;
}

export async function fetchDocumentParts(projectId: string, source: string): Promise<Chunk[]> {
  const res = await fetch(`${BASE}/documents/${projectId}?${new URLSearchParams({ source })}`);
  if (!res.ok) throw new Error("document not found");
  return res.json();
}

export async function* askDocument(projectId: string, source: string, question: string): AsyncGenerator<{ plan?: DocPlan; progress?: string; token?: string }> {
  const res = await fetch(`${BASE}/documents/${projectId}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ source, question }),
  });
  for await (const msg of readEvents(res)) {
    if (msg.mode) yield { plan: msg as unknown as DocPlan };
    else if (msg.progress) yield { progress: String(msg.progress) };
    else if (msg.token) yield { token: String(msg.token) };
  }
}

// incidents

export interface TimelineEvent {
  kind: "spike" | "commit" | "issue";
  time: string;
  end?: string;
  title: string;
  detail: string;
  service?: string;
  level?: string;
  z?: number;
  sha?: string;
  repo?: string;
  files?: string[];
  number?: number;
}

export async function fetchTimeline(projectId: string, start: string, end: string): Promise<TimelineEvent[]> {
  const res = await fetch(`${BASE}/incidents/${projectId}/timeline?${new URLSearchParams({ start, end })}`);
  if (!res.ok) {
    // 422 tells what is wrong, like end before start
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : "could not load the timeline");
  }
  return res.json();
}

export async function fetchSpikeLogs(projectId: string, e: TimelineEvent): Promise<{ id: string; time: string; text: string }[]> {
  const q = new URLSearchParams({ service: e.service ?? "", level: e.level ?? "", start: e.time, end: e.end ?? e.time });
  const res = await fetch(`${BASE}/incidents/${projectId}/logs?${q}`);
  if (!res.ok) throw new Error("could not load the log lines");
  return res.json();
}

export interface IncidentReport {
  id: string;
  title: string;
  start: string;
  end: string;
  body: string;
  created_at: string;
  updated_at: string;
}

export async function* draftIncident(projectId: string, start: string, end: string): AsyncGenerator<string> {
  const res = await fetch(`${BASE}/incidents/${projectId}/draft`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ start, end }),
  });
  for await (const msg of readEvents(res)) {
    if (msg.token) yield String(msg.token);
  }
}

export async function fetchReports(projectId: string): Promise<IncidentReport[]> {
  const res = await fetch(`${BASE}/incidents/${projectId}/reports`);
  if (!res.ok) throw new Error("could not load reports");
  return res.json();
}

export async function saveReport(projectId: string, data: Pick<IncidentReport, "title" | "start" | "end" | "body">, id?: string): Promise<IncidentReport> {
  const res = await fetch(`${BASE}/incidents/${projectId}/reports${id ? `/${id}` : ""}`, {
    method: id ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("could not save the report");
  return res.json();
}
