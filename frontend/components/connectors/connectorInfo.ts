import { GitBranch, Github, Terminal, type LucideIcon } from "lucide-react";
import type { ConnectorConfig, ConnectorType } from "@/lib/api";

// same colours as the source types: issues green, logs orange
export const CONNECTOR_TYPES: Record<ConnectorType, { label: string; Icon: LucideIcon; tone: string }> = {
  github_issues: { label: "GitHub issues", Icon: Github, tone: "text-hl-green" },
  http_log: { label: "HTTP logs", Icon: Terminal, tone: "text-hl-orange" },
  git_repo: { label: "Git repository", Icon: GitBranch, tone: "text-hl-yellow" },
};

export function connectorName(c: ConnectorConfig): string {
  try {
    const cfg = JSON.parse(c.config_json);
    if (c.connector_type === "github_issues") return `${cfg.owner}/${cfg.repo}`;
    if (c.connector_type === "git_repo") return repoName(cfg.url ?? "") + (cfg.branch ? ` @ ${cfg.branch}` : "");
    return new URL(cfg.url ?? "").host;
  } catch {
    return c.connector_type;
  }
}

// server times are utc without "Z", add it
export function serverTime(iso: string): number {
  return Date.parse(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : `${iso}Z`);
}

// same rule as the server
export function repoName(url: string): string {
  const remote = url.includes("://");
  const path = remote ? new URL(url).pathname : url;
  const parts = path.replace(/\.git$/, "").split("/").filter(Boolean);
  return (remote ? parts.slice(-2) : parts.slice(-1)).join("/");
}

export function minutesLabel(min: number): string {
  if (min < 60) return `${min} min`;
  if (min < 1440) return `${Math.round(min / 60)} h`;
  return `${Math.round(min / 1440)} d`;
}

export function lastSync(c: ConnectorConfig, now = Date.now()): string {
  if (!c.last_polled_at) return "never";
  const min = Math.round((now - serverTime(c.last_polled_at)) / 60000);
  if (min < 1) return "just now";
  return `${minutesLabel(min)} ago`;
}

export function nextSync(c: ConnectorConfig, now = Date.now()): string {
  if (!c.is_active) return "paused";
  if (!c.last_polled_at) return "soon";
  const due = serverTime(c.last_polled_at) + c.poll_interval * 60000;
  const min = Math.round((due - now) / 60000);
  return min <= 0 ? "due now" : `in ${minutesLabel(min)}`;
}

export type ConnectorState = "failed" | "active" | "paused";

export function connectorState(c: ConnectorConfig): ConnectorState {
  if (c.last_run_status === "failed") return "failed";
  return c.is_active ? "active" : "paused";
}
