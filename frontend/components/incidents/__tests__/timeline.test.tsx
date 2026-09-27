// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ fetchSpikeLogs: vi.fn() }));
vi.mock("@/lib/api", () => api);

import { Timeline } from "../Timeline";
import { lastHours, shortTime, utcMinute } from "../timeRange";

afterEach(cleanup);

const events = [
  { kind: "commit" as const, time: "2026-09-05T09:55", title: "retry without backoff", detail: "Ana · billing", sha: "c1aaaaaaaaaaaa", repo: "billing", files: ["app/worker.py"] },
  { kind: "spike" as const, time: "2026-09-05T10:00", end: "2026-09-05T10:10", title: "error spike in worker", detail: "55 lines in 5 min, usual 3", service: "worker", level: "error", z: 9.1 },
  { kind: "issue" as const, time: "2026-09-05T10:07", title: "#41 Charges failing", detail: "open · acme/billing", number: 41 },
];

describe("time range", () => {
  it("works in utc minutes", () => {
    const now = new Date("2026-09-05T12:00:30Z");
    expect(utcMinute(now)).toBe("2026-09-05T12:00");
    expect(lastHours(6, now)).toEqual({ start: "2026-09-05T06:00", end: "2026-09-05T12:01" });
    expect(shortTime("2026-09-05T10:07", false)).toBe("10:07");
    expect(shortTime("2026-09-05T10:07", true)).toBe("Sep 5 10:07");
  });
});

describe("Timeline", () => {
  it("lists events and opens the log lines of a spike", async () => {
    api.fetchSpikeLogs.mockResolvedValue([{ id: "a", time: "2026-09-05T10:02:10", text: "ERROR charge timeout" }]);
    render(<Timeline projectId="p1" events={events} withDay={false} />);
    expect(screen.getAllByRole("row")).toHaveLength(4);
    expect(screen.getByText("10:00")).toBeTruthy();
    expect(screen.getByText("z 9.1")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: /error spike in worker/ }));
    expect(await screen.findByText("ERROR charge timeout")).toBeTruthy();
    expect(api.fetchSpikeLogs).toHaveBeenCalledWith("p1", events[1]);
    await userEvent.click(screen.getByRole("button", { name: /retry without backoff/ }));
    expect(screen.getByText("app/worker.py")).toBeTruthy();
  });
});
