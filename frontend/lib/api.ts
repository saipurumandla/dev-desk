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
  if (!res.ok || !res.body) throw new Error("stream failed");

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
      try {
        const { token } = JSON.parse(payload) as { token: string };
        yield token;
      } catch {}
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
