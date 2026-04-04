import { afterEach, describe, expect, it, vi } from "vitest";
import { createSessionToken, verifySessionToken } from "../session";

afterEach(() => vi.useRealTimers());

describe("session token", () => {
  it("round trips the username", async () => {
    const token = await createSessionToken("maya");
    expect(await verifySessionToken(token)).toEqual({ username: "maya" });
  });

  it("keeps dots in usernames", async () => {
    const token = await createSessionToken("maya.k");
    expect(await verifySessionToken(token)).toEqual({ username: "maya.k" });
  });

  it("rejects a changed username or signature", async () => {
    const token = await createSessionToken("maya");
    const [ts, , sig] = token.split(".");
    expect(await verifySessionToken(`${ts}.admin.${sig}`)).toBeNull();
    expect(await verifySessionToken(`${ts}.maya.${"0".repeat(64)}`)).toBeNull();
    expect(await verifySessionToken("garbage")).toBeNull();
    expect(await verifySessionToken(undefined)).toBeNull();
  });

  it("expires after seven days", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-04-01T10:00:00Z"));
    const token = await createSessionToken("maya");
    vi.setSystemTime(new Date("2026-04-08T10:00:01Z"));
    expect(await verifySessionToken(token)).toBeNull();
  });
});
