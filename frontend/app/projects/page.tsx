"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { fetchProjects, createProject, type Project } from "@/lib/api";
import { motion, AnimatePresence } from "framer-motion";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [newName, setNewName] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchProjects()
      .then(setProjects)
      .finally(() => setLoading(false));
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!newName.trim()) return;
    const p = await createProject(newName.trim());
    setProjects((prev) => [p, ...prev]);
    setNewName("");
  }

  return (
    <div className="min-h-screen bg-[#09090b] p-8">
      <div className="max-w-2xl mx-auto space-y-6">
        <h1 className="text-2xl font-semibold text-zinc-50">Projects</h1>
        <form onSubmit={handleCreate} className="flex gap-2">
          <input
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="New project name"
            className="flex-1 px-3 py-2 rounded-lg bg-zinc-800 border border-zinc-700 text-zinc-50 text-sm placeholder:text-zinc-500 focus:outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-indigo-500 hover:bg-indigo-600 text-white text-sm font-medium transition-colors"
          >
            Create
          </button>
        </form>
        {loading ? (
          <div className="space-y-2">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-16 rounded-xl bg-zinc-900 animate-pulse" />
            ))}
          </div>
        ) : (
          <AnimatePresence>
            {projects.map((p) => (
              <motion.div
                key={p.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="rounded-xl bg-zinc-900 border border-zinc-800 p-4"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-zinc-50 font-medium text-sm">{p.name}</p>
                    <p className="text-zinc-500 text-xs mt-0.5">{p.document_count} docs</p>
                  </div>
                  <div className="flex gap-2">
                    <Link
                      href={`/upload/${p.id}`}
                      className="px-3 py-1.5 rounded-lg text-xs bg-zinc-800 hover:bg-zinc-700 text-zinc-300 transition-colors"
                    >
                      Upload
                    </Link>
                    <Link
                      href={`/chat/${p.id}`}
                      className="px-3 py-1.5 rounded-lg text-xs bg-indigo-500/15 hover:bg-indigo-500/25 text-indigo-400 transition-colors"
                    >
                      Chat
                    </Link>
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        )}
      </div>
    </div>
  );
}
