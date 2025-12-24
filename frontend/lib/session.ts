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

function _fromHex(hex: string): Uint8Array {
  const arr = new Uint8Array(hex.length / 2);
  for (let i = 0; i < hex.length; i += 2) {
    arr[i / 2] = parseInt(hex.slice(i, i + 2), 16);
  }
  return arr;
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

export async function createSessionToken(): Promise<string> {
  const ts = Date.now().toString();
  const key = await _getKey();
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(ts));
  return `${ts}.${_toHex(sig)}`;
}

export async function verifySessionToken(token: string | undefined): Promise<boolean> {
  if (!token) return false;
  const dot = token.indexOf(".");
  if (dot === -1) return false;
  const ts = token.slice(0, dot);
  const sigHex = token.slice(dot + 1);
  try {
    const key = await _getKey();
    const valid = await crypto.subtle.verify(
      "HMAC",
      key,
      _fromHex(sigHex),
      new TextEncoder().encode(ts),
    );
    return valid && Date.now() - parseInt(ts, 10) < TTL_MS;
  } catch {
    return false;
  }
}
