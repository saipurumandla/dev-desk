// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ConnectorConfig } from "@/lib/api";

const api = vi.hoisted(() => ({
  deleteConnector: vi.fn(),
  patchConnector: vi.fn(),
  triggerSync: vi.fn(),
  createConnector: vi.fn(),
}));
vi.mock("@/lib/api", () => api);

import { ConnectorForm } from "../ConnectorForm";
import { ConnectorTable } from "../ConnectorTable";
import { SyncOutput } from "../SyncOutput";

const conn: ConnectorConfig = {
  id: "c1", project_id: "p1", connector_type: "github_issues",
  config_json: JSON.stringify({ owner: "acme", repo: "billing" }),
  poll_interval: 60, retention_days: null, is_active: true,
  last_polled_at: null, last_run_status: "failed", last_run_error: "403 rate limited",
  created_at: "2026-05-01 00:00:00",
};

beforeEach(() => Object.values(api).forEach((f) => f.mockReset()));
afterEach(cleanup);

function table(over: Partial<ConnectorConfig> = {}) {
  const props = { onChanged: vi.fn(), onDeleted: vi.fn(), onSync: vi.fn() };
  render(<ConnectorTable projectId="p1" connectors={[{ ...conn, ...over }]} {...props} />);
  return props;
}

describe("ConnectorTable", () => {
  it("shows name, failure reason and plain settings", () => {
    table();
    expect(screen.getByText("acme/billing")).toBeTruthy();
    expect(screen.getByText("403 rate limited")).toBeTruthy();
    expect(screen.getByText("1 h")).toBeTruthy();
    expect(screen.getByText("always")).toBeTruthy();
  });

  it("asks once more before deleting", async () => {
    api.deleteConnector.mockResolvedValue(undefined);
    const p = table();
    await userEvent.click(screen.getByRole("button", { name: /Delete/ }));
    expect(api.deleteConnector).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: /Really delete/ }));
    await waitFor(() => expect(p.onDeleted).toHaveBeenCalledWith("c1"));
  });

  it("pause sends the change and passes the saved row up", async () => {
    api.patchConnector.mockResolvedValue({ ...conn, is_active: false });
    const p = table();
    await userEvent.click(screen.getByRole("button", { name: /Pause/ }));
    expect(api.patchConnector).toHaveBeenCalledWith("p1", "c1", { is_active: false });
    await waitFor(() => expect(p.onChanged).toHaveBeenCalledWith(expect.objectContaining({ is_active: false })));
  });

  it("shows the error when sync fails", async () => {
    api.triggerSync.mockRejectedValue(new Error("failed to trigger sync"));
    table();
    await userEvent.click(screen.getByRole("button", { name: /Sync/ }));
    expect((await screen.findByRole("alert")).textContent).toBe("failed to trigger sync");
  });
});

describe("ConnectorForm", () => {
  it("checks fields before sending, then creates", async () => {
    api.createConnector.mockResolvedValue(conn);
    const onCreated = vi.fn();
    const onOpenChange = vi.fn();
    render(<ConnectorForm projectId="p1" open onOpenChange={onOpenChange} onCreated={onCreated} />);
    await userEvent.click(screen.getByRole("button", { name: "Add connector" }));
    expect(screen.getByRole("alert").textContent).toBe("Owner and repository are needed.");
    expect(api.createConnector).not.toHaveBeenCalled();

    await userEvent.type(screen.getByPlaceholderText("acme"), "acme");
    expect(screen.queryByRole("alert")).toBeNull();
    await userEvent.type(screen.getByPlaceholderText("billing-service"), "billing");
    await userEvent.click(screen.getByRole("button", { name: "Add connector" }));
    await waitFor(() => expect(onCreated).toHaveBeenCalledWith(conn));
    expect(api.createConnector.mock.calls[0][1]).toMatchObject({ connector_type: "github_issues", poll_interval: 15, retention_days: 60 });
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("switches to http fields", async () => {
    render(<ConnectorForm projectId="p1" open onOpenChange={() => {}} onCreated={() => {}} />);
    await userEvent.click(screen.getByRole("radio", { name: /HTTP logs/ }));
    expect(screen.getByRole("radio", { name: /HTTP logs/ }).getAttribute("aria-checked")).toBe("true");
    expect(screen.getByText("URL")).toBeTruthy();
    expect(screen.queryByText("Owner")).toBeNull();
  });
});

class FakeSource {
  static last: FakeSource;
  listeners: Record<string, (e: { data?: string }) => void> = {};
  closed = false;
  constructor(public url: string) {
    FakeSource.last = this;
  }
  addEventListener(name: string, f: (e: { data?: string }) => void) {
    this.listeners[name] = f;
  }
  close() {
    this.closed = true;
  }
  fire(name: string, data: object) {
    act(() => this.listeners[name]?.({ data: JSON.stringify(data) }));
  }
}

describe("SyncOutput", () => {
  it("prints events and tells the page when the sync is over", () => {
    Element.prototype.scrollIntoView = vi.fn();
    vi.stubGlobal("EventSource", FakeSource);
    const onFinished = vi.fn();
    render(<SyncOutput projectId="p1" connector={conn} jobId="job-12345678" onClose={() => {}} onFinished={onFinished} />);
    const es = FakeSource.last;
    expect(es.url).toBe("/api/connectors/p1/c1/sync/job-12345678/stream");
    es.fire("progress", { fetched: 2, new: 1, duplicate: 1 });
    expect(screen.getByText(/fetched 2, new 1, same as before 1/)).toBeTruthy();
    expect(onFinished).not.toHaveBeenCalled();
    es.fire("done", { total: 1, ms: 40 });
    expect(screen.getByText(/finished: 1 new items in 40 ms/)).toBeTruthy();
    expect(onFinished).toHaveBeenCalledTimes(1);
    expect(es.closed).toBe(true);
    vi.unstubAllGlobals();
  });
});
