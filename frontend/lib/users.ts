// DEVDESK_USERS format: "alice:pass1,bob:pass2"
// Falls back to DEVDESK_PASSWORD=... for single-user setups

export function verifyCredentials(username: string, password: string): boolean {
  const multi = process.env.DEVDESK_USERS;
  if (multi) {
    const map = parseUsers(multi);
    return map.get(username) === password;
  }
  // single-user fallback
  return username === "admin" && password === (process.env.DEVDESK_PASSWORD ?? "");
}

export function parseUsers(raw: string): Map<string, string> {
  const map = new Map<string, string>();
  for (const entry of raw.split(",")) {
    const colon = entry.indexOf(":");
    if (colon === -1) continue;
    const user = entry.slice(0, colon).trim();
    const pass = entry.slice(colon + 1).trim();
    if (user && pass) map.set(user, pass);
  }
  return map;
}
