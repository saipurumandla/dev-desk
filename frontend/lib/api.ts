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

export interface RetrieveResponse {
  answer: string;
  citations: string[];
  chunks: Chunk[];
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

export async function askQuestion(
  projectId: string,
  query: string,
  topK = 5,
  sourceType?: string
): Promise<RetrieveResponse> {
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
