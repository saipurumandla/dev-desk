import { describe, expect, it } from "vitest";
import { fillDays, percent, seconds } from "../activityData";

describe("activity data", () => {
  it("fills days without questions with 0, oldest first", () => {
    const days = fillDays([{ date: "2026-05-22", count: 3 }, { date: "2026-05-20", count: 1 }], 4, new Date("2026-05-22T18:00:00Z"));
    expect(days).toEqual([
      { date: "2026-05-19", count: 0 },
      { date: "2026-05-20", count: 1 },
      { date: "2026-05-21", count: 0 },
      { date: "2026-05-22", count: 3 },
    ]);
  });

  it("crosses month ends", () => {
    expect(fillDays([], 3, new Date("2026-06-01T01:00:00Z")).map((d) => d.date)).toEqual(["2026-05-30", "2026-05-31", "2026-06-01"]);
  });

  it("formats time and share", () => {
    expect(seconds(840)).toBe("840 ms");
    expect(seconds(12345)).toBe("12.3 s");
    expect(percent(0.876)).toBe("88%");
    expect(percent(null)).toBe("-");
  });
});
