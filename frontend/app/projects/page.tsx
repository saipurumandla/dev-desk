"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/shell/AppShell";
import { createProject, fetchProjects, type Project } from "@/lib/api";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [newName, setNewName] = useState("");
  const [error, setError] = useState("");
  const router = useRouter();

  useEffect(() => {
    fetchProjects().then(setProjects).catch(() => setError("Could not load projects. Is the backend running?"));
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!newName.trim()) return;
    try {
      const p = await createProject(newName.trim());
      router.push(`/upload/${p.id}`);
    } catch {
      setError("Could not create the project. Try again.");
    }
  }

  return (
    <AppShell section="projects">
      <div className="max-w-4xl space-y-4 px-6 py-5">
        <h1 className="text-xl font-semibold">Projects</h1>
        <form onSubmit={handleCreate} className="flex items-end gap-2">
          <label className="flex-1 text-sm">
            <span className="mb-1 block text-muted">New project</span>
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="e.g. billing-service"
              className="h-8 w-full rounded border border-line bg-bg px-2 text-sm text-text placeholder:text-muted focus:border-accent focus:outline-none"
            />
          </label>
          <button type="submit" disabled={!newName.trim()} className="h-8 rounded bg-accent px-3 text-sm font-medium text-accent-text disabled:opacity-50">
            Create project
          </button>
        </form>
        {error && <p className="text-sm text-sev-high" role="alert">{error}</p>}
        {projects === null && !error ? (
          <p className="text-sm text-muted">Loading projects…</p>
        ) : projects?.length === 0 ? (
          <p className="text-sm text-muted">No projects yet. Create one above, then upload files or add a connector.</p>
        ) : projects ? (
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs text-muted">
                <th className="py-2 pr-4 font-medium">Name</th>
                <th className="py-2 pr-4 text-right font-medium">Documents</th>
                <th className="py-2 pr-4 font-medium">Last indexed</th>
                <th className="py-2 font-medium"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {projects.map((p) => (
                <tr key={p.id} className="h-8 border-b border-line">
                  <td className="pr-4"><Link href={`/chat/${p.id}`} className="text-text hover:text-accent">{p.name}</Link></td>
                  <td className="pr-4 text-right tabular-nums">{p.document_count}</td>
                  <td className="pr-4 text-muted">{p.last_indexed_at ? new Date(p.last_indexed_at).toLocaleString() : "never"}</td>
                  <td className="space-x-3 text-right">
                    <Link href={`/upload/${p.id}`} className="text-muted hover:text-text">Upload</Link>
                    <Link href={`/chat/${p.id}`} className="text-accent hover:underline">Ask</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}
      </div>
    </AppShell>
  );
}
