import { describe as group, expect, it } from "vitest";
import type { ConnectorConfig } from "@/lib/api";
import { buildConfig, EMPTY_FIELDS } from "../connectorConfig";
import { connectorName, connectorState, lastSync, minutesLabel, nextSync } from "../connectorInfo";
import { describe } from "../SyncOutput";
import { fileKind } from "@/components/upload/fileKind";

const NOW = Date.parse("2026-05-20T12:00:00Z");
const base: ConnectorConfig = {
  id: "c1", project_id: "p1", connector_type: "github_issues",
  config_json: JSON.stringify({ owner: "acme", repo: "billing" }),
  poll_interval: 15, retention_days: 60, is_active: true,
  last_polled_at: "2026-05-20T11:50:00Z", last_run_status: "completed", last_run_error: null,
  created_at: "2026-05-01T00:00:00Z",
};

group("connector info", () => {
  it("names repos and hosts", () => {
    expect(connectorName(base)).toBe("acme/billing");
    expect(connectorName({ ...base, connector_type: "http_log", config_json: '{"url":"https://logs.acme.io:8443/v1"}' })).toBe("logs.acme.io:8443");
    expect(connectorName({ ...base, config_json: "not json" })).toBe("github_issues");
  });

  it("tells when it synced and syncs next", () => {
    expect(lastSync(base, NOW)).toBe("10 min ago");
    expect(nextSync(base, NOW)).toBe("in 5 min");
    expect(nextSync({ ...base, poll_interval: 5 }, NOW)).toBe("due now");
    expect(nextSync({ ...base, is_active: false }, NOW)).toBe("paused");
    expect(lastSync({ ...base, last_polled_at: null }, NOW)).toBe("never");
    expect(minutesLabel(240)).toBe("4 h");
    expect(minutesLabel(1440)).toBe("1 d");
  });

  it("reads naive server times as utc", () => {
    expect(lastSync({ ...base, last_polled_at: "2026-05-20T11:50:00" }, NOW)).toBe("10 min ago");
    expect(nextSync({ ...base, last_polled_at: "2026-05-20 11:50:00.123456" }, NOW)).toBe("in 5 min");
  });

  it("failed wins over paused", () => {
    expect(connectorState({ ...base, is_active: false, last_run_status: "failed" })).toBe("failed");
    expect(connectorState({ ...base, is_active: false })).toBe("paused");
  });
});

group("connector form", () => {
  it("builds github config with clean labels", () => {
    const r = buildConfig("github_issues", { ...EMPTY_FIELDS, owner: " acme ", repo: "billing", labels: "bug, , incident" });
    expect("error" in r).toBe(false);
    if (!("error" in r)) {
      expect(JSON.parse(r.config_json)).toMatchObject({ owner: "acme", labels: ["bug", "incident"] });
      expect(r.retention_days).toBe(60);
    }
  });

  it("keeps forever when days is empty, drops blank headers", () => {
    const r = buildConfig("http_log", { ...EMPTY_FIELDS, url: "https://x.io/logs", retentionDays: "", headers: [{ key: "", value: "a" }, { key: "Auth", value: "t" }] });
    if ("error" in r) throw new Error(r.error);
    expect(r.retention_days).toBeNull();
    expect(JSON.parse(r.config_json).headers).toEqual({ Auth: "t" });
  });

  it("says what is wrong", () => {
    expect(buildConfig("github_issues", EMPTY_FIELDS)).toEqual({ error: "Owner and repository are needed." });
    expect(buildConfig("http_log", { ...EMPTY_FIELDS, url: "ftp://x" })).toHaveProperty("error");
    expect(buildConfig("http_log", { ...EMPTY_FIELDS, url: "https://x.io", retentionDays: "2.5" })).toHaveProperty("error");
  });
});

group("sync output and file kinds", () => {
  it("reads sync events as sentences", () => {
    expect(describe("progress", { fetched: 4, new: 1, duplicate: 3 })).toBe("fetched 4, new 1, same as before 3");
    expect(describe("done", {})).toBe("finished");
    expect(describe("error", { message: "403 rate limited" })).toBe("failed: 403 rate limited");
  });

  it("guesses the type from the file name", () => {
    expect(fileKind("api.LOG").label).toBe("Log");
    expect(fileKind("issues.json").label).toBe("Issues");
    expect(fileKind("runbook.md").label).toBe("Note");
    expect(fileKind("spec.pdf").label).toBe("Doc");
  });
});

group("git connector", () => {
  it("builds config and checks url and branch", () => {
    const ok = buildConfig("git_repo", { ...EMPTY_FIELDS, repoUrl: " https://github.com/acme/billing.git ", branch: "release/2.1" });
    if ("error" in ok) throw new Error(ok.error);
    expect(JSON.parse(ok.config_json)).toEqual({ url: "https://github.com/acme/billing.git", branch: "release/2.1" });
    expect(ok.retention_days).toBeNull();
    expect(buildConfig("git_repo", { ...EMPTY_FIELDS, repoUrl: "git@github.com:acme/x.git" })).toHaveProperty("error");
    expect(buildConfig("git_repo", { ...EMPTY_FIELDS, repoUrl: "/srv/x", branch: "-x" })).toHaveProperty("error");
  });

  it("names repos like the server", () => {
    const c = { ...base, connector_type: "git_repo" as const };
    expect(connectorName({ ...c, config_json: '{"url":"https://github.com/acme/billing.git","branch":"main"}' })).toBe("acme/billing @ main");
    expect(connectorName({ ...c, config_json: '{"url":"/srv/mirrors/billing"}' })).toBe("billing");
  });
});
