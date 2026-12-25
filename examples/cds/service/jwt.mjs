// Checks the JSON Web Token a CDS client sends with each call (CDS Hooks 2.0, "Trusting CDS Clients").
// Uses only Node's own crypto module, so every step is visible here.
import { createPublicKey, verify as verifySignature } from "node:crypto";

/** Thrown for any token the service should refuse; the server answers 401. */
export class AuthError extends Error {}

// Asymmetric algorithms only: the spec forbids "none" and shared-secret (HMAC) algorithms.
// It recommends ES384 and RS384, and a client may use another asymmetric algorithm, so this
// service also accepts ES256 and RS256. Add any other a client you trust actually uses.
const ALGORITHMS = {
  ES384: { kty: "EC", hash: "sha384", options: { dsaEncoding: "ieee-p1363" } }, // JWS carries r||s, not DER
  ES256: { kty: "EC", hash: "sha256", options: { dsaEncoding: "ieee-p1363" } },
  RS384: { kty: "RSA", hash: "sha384", options: {} },
  RS256: { kty: "RSA", hash: "sha256", options: {} },
};

const b64urlJson = (part) => JSON.parse(Buffer.from(part, "base64url").toString("utf8"));

/**
 * Make a checker. trusted: [{ iss, jku }] -- the clients this service accepts, each with the
 * URL of its JSON Web Key Set. The service fetches keys only from these URLs, never from a
 * URL a token names on its own.
 */
export function makeVerifier({ trusted, fetchJson = defaultFetchJson, clockSkew = 60, maxLifetime = 300 }) {
  const seen = new Map();       // jti -> exp, to refuse a token sent twice
  const keySets = new Map();    // jku -> { keys, at }

  async function keysFor(jku, { refresh = false } = {}) {
    const cached = keySets.get(jku);
    if (cached && !refresh && Date.now() - cached.at < 5 * 60 * 1000) return cached.keys;
    const { keys } = await fetchJson(jku);
    keySets.set(jku, { keys, at: Date.now() });
    return keys;
  }

  return async function check(authorization, { audience }) {
    const match = /^Bearer (.+)$/.exec(authorization ?? "");
    if (!match) throw new AuthError("Missing bearer token");
    const parts = match[1].split(".");
    if (parts.length !== 3) throw new AuthError("Not a signed JWT");

    let header, claims;
    try { header = b64urlJson(parts[0]); claims = b64urlJson(parts[1]); }
    catch { throw new AuthError("Token is not valid JSON"); }

    const algorithm = ALGORITHMS[header.alg];
    if (!algorithm) throw new AuthError(`Algorithm ${header.alg} is not accepted`);
    if (header.typ !== "JWT") throw new AuthError("typ must be JWT");
    if (!header.kid) throw new AuthError("kid is required");

    const client = trusted.find((c) => c.iss === claims.iss);
    if (!client) throw new AuthError(`Unknown issuer ${claims.iss}`);
    if (header.jku && header.jku !== client.jku) throw new AuthError("jku does not match this issuer");

    // Find the key by kid. A miss may mean the client rotated keys, so fetch once more.
    let key = (await keysFor(client.jku)).find((k) => k.kid === header.kid);
    if (!key) key = (await keysFor(client.jku, { refresh: true })).find((k) => k.kid === header.kid);
    if (!key) throw new AuthError(`No key ${header.kid} for ${claims.iss}`);
    if (key.kty !== algorithm.kty) throw new AuthError(`Key ${header.kid} is not a ${algorithm.kty} key, as ${header.alg} needs`);

    const signed = Buffer.from(`${parts[0]}.${parts[1]}`);
    const signature = Buffer.from(parts[2], "base64url");
    const publicKey = createPublicKey({ key, format: "jwk" });
    if (!verifySignature(algorithm.hash, signed, { key: publicKey, ...algorithm.options }, signature)) {
      throw new AuthError("Bad signature");
    }

    const now = Math.floor(Date.now() / 1000);
    const audiences = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
    if (!audiences.includes(audience)) throw new AuthError(`Token is for ${claims.aud}, not ${audience}`);
    if (typeof claims.exp !== "number" || claims.exp < now - clockSkew) throw new AuthError("Token has expired");
    if (typeof claims.iat !== "number" || claims.iat > now + clockSkew) throw new AuthError("Token is issued in the future");
    if (claims.exp - claims.iat > maxLifetime) throw new AuthError("Token lives too long");
    if (!claims.jti) throw new AuthError("jti is required");

    for (const [jti, exp] of seen) if (exp < now - clockSkew) seen.delete(jti);
    if (seen.has(claims.jti)) throw new AuthError("Token was already used");
    seen.set(claims.jti, claims.exp);

    return { iss: claims.iss, tenant: claims.tenant ?? null };
  };
}

async function defaultFetchJson(url) {
  let response;
  try {
    response = await fetch(url, { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(3000) });
  } catch (error) {
    throw new AuthError(`Could not fetch keys from ${url}: ${error.name === "TimeoutError" ? "timed out" : error.message}`);
  }
  if (!response.ok) throw new AuthError(`Could not fetch keys from ${url}: ${response.status}`);
  return response.json();
}
