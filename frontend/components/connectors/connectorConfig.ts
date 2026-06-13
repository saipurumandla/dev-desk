import type { ConnectorType } from "@/lib/api";

export interface ConnectorFields {
  owner: string;
  repo: string;
  state: "all" | "open" | "closed";
  labels: string;
  url: string;
  method: "GET" | "POST";
  headers: { key: string; value: string }[];
  cursorField: string;
  repoUrl: string;
  branch: string;
  pollInterval: number;
  retentionDays: string;
}

export const EMPTY_FIELDS: ConnectorFields = {
  owner: "", repo: "", state: "all", labels: "",
  url: "", method: "GET", headers: [], cursorField: "",
  repoUrl: "", branch: "",
  pollInterval: 15, retentionDays: "60",
};

type Built = { config_json: string; poll_interval: number; retention_days: number | null } | { error: string };

export function buildConfig(type: ConnectorType, f: ConnectorFields): Built {
  const days = f.retentionDays.trim() ? Number(f.retentionDays) : null;
  if (type !== "git_repo" && days !== null && !(Number.isInteger(days) && days > 0)) return { error: "Keep for must be a whole number of days." };
  let config: object;
  if (type === "github_issues") {
    if (!f.owner.trim() || !f.repo.trim()) return { error: "Owner and repository are needed." };
    config = {
      owner: f.owner.trim(), repo: f.repo.trim(), state: f.state,
      labels: f.labels.split(",").map((s) => s.trim()).filter(Boolean), since: null,
    };
  } else if (type === "git_repo") {
    const url = f.repoUrl.trim();
    if (!url.startsWith("https://") && !url.startsWith("/")) return { error: "Repository must be an https:// url or a local path." };
    if (f.branch.trim() && !/^(?!-)[A-Za-z0-9._/-]{1,200}$/.test(f.branch.trim())) return { error: "Branch name is not valid." };
    config = { url, branch: f.branch.trim() || null };
  } else {
    try {
      if (!/^https?:$/.test(new URL(f.url.trim()).protocol)) throw new Error();
    } catch {
      return { error: "URL must start with http:// or https://." };
    }
    const headers = Object.fromEntries(f.headers.filter((h) => h.key.trim()).map((h) => [h.key.trim(), h.value]));
    config = { url: f.url.trim(), method: f.method, headers, cursor_field: f.cursorField.trim() || null, cursor_value: null };
  }
  return { config_json: JSON.stringify(config), poll_interval: f.pollInterval, retention_days: type === "git_repo" ? null : days };
}
