export const COOKIE_NAME = "devdesk_session";
const TTL_MS = 7 * 24 * 60 * 60 * 1000;

function _secret(): string {
  return process.env.SESSION_SECRET ?? "dev-secret-change-in-production";
}

function _toHex(buf: ArrayBuffer): string {
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function _fromHex(hex: string): ArrayBuffer {
  const arr = new Uint8Array(hex.length / 2);
  for (let i = 0; i < hex.length; i += 2) {
    arr[i / 2] = parseInt(hex.slice(i, i + 2), 16);
  }
  return arr.buffer as ArrayBuffer;
}

async function _getKey(): Promise<CryptoKey> {
  return crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(_secret()),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign", "verify"],
  );
}

// Token format: `{ts}.{username}.{hmac(ts.username)}`
export async function createSessionToken(username: string): Promise<string> {
  const ts = Date.now().toString();
  const payload = `${ts}.${username}`;
  const key = await _getKey();
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(payload));
  return `${payload}.${_toHex(sig)}`;
}

export interface SessionInfo {
  username: string;
}

export async function verifySessionToken(
  token: string | undefined,
): Promise<SessionInfo | null> {
  if (!token) return null;
  const parts = token.split(".");
  if (parts.length < 3) return null;
  const sigHex = parts[parts.length - 1];
  const payload = parts.slice(0, -1).join(".");
  const ts = parts[0];
  const username = parts.slice(1, -1).join(".");
  try {
    const key = await _getKey();
    const valid = await crypto.subtle.verify(
      "HMAC",
      key,
      _fromHex(sigHex),
      new TextEncoder().encode(payload),
    );
    if (!valid) return null;
    if (Date.now() - parseInt(ts, 10) > TTL_MS) return null;
    return { username };
  } catch {
    return null;
  }
}
