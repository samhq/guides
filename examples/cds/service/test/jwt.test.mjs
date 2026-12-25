// The token checks: one good token, and one test for each way a token can be wrong.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHmac, generateKeyPairSync, randomUUID, sign } from "node:crypto";
import { AuthError, makeVerifier } from "../jwt.mjs";

const ISS = "http://ehr.example";
const JKU = "http://ehr.example/.well-known/jwks.json";
const AUD = "http://localhost:3300/cds-services/bp-follow-up";

const ec = generateKeyPairSync("ec", { namedCurve: "P-384" });
const ec256 = generateKeyPairSync("ec", { namedCurve: "P-256" });
const other = generateKeyPairSync("ec", { namedCurve: "P-384" });
const rsa = generateKeyPairSync("rsa", { modulusLength: 2048 });
const jwk = (pair, kid, alg) => ({ ...pair.publicKey.export({ format: "jwk" }), kid, alg, use: "sig" });
const jwks = { keys: [jwk(ec, "ec-1", "ES384"), jwk(rsa, "rsa-1", "RS384"), jwk(ec256, "ec256-1", "ES256")] };

const b64 = (o) => Buffer.from(JSON.stringify(o)).toString("base64url");

function token({ header = {}, claims = {}, key = ec, alg = "ES384" } = {}) {
  const now = Math.floor(Date.now() / 1000);
  const kid = { RS384: "rsa-1", RS256: "rsa-1", ES256: "ec256-1" }[alg] ?? "ec-1";
  const h = { alg, typ: "JWT", kid, jku: JKU, ...header };
  const c = { iss: ISS, aud: AUD, iat: now, exp: now + 300, jti: randomUUID(), ...claims };
  const input = `${b64(h)}.${b64(c)}`;
  const options = alg.startsWith("ES") ? { key: key.privateKey, dsaEncoding: "ieee-p1363" } : key.privateKey;
  const hash = alg.endsWith("256") ? "sha256" : "sha384";
  return `Bearer ${input}.${sign(hash, Buffer.from(input), options).toString("base64url")}`;
}

function verifier(keys = jwks) {
  let fetches = 0;
  const check = makeVerifier({
    trusted: [{ iss: ISS, jku: JKU }],
    fetchJson: async (url) => { assert.equal(url, JKU); fetches++; return keys; },
  });
  check.fetches = () => fetches;
  return check;
}

const refused = (promise, pattern) => assert.rejects(promise, (e) => e instanceof AuthError && pattern.test(e.message));

test("a good ES384 token is accepted, and the key set is fetched once", async () => {
  const check = verifier();
  assert.deepEqual(await check(token(), { audience: AUD }), { iss: ISS, tenant: null });
  await check(token(), { audience: AUD });
  assert.equal(check.fetches(), 1);
});

test("a good RS384 token is accepted", async () => {
  assert.equal((await verifier()(token({ alg: "RS384", key: rsa }), { audience: AUD })).iss, ISS);
});

test("the tenant claim is passed on", async () => {
  assert.equal((await verifier()(token({ claims: { tenant: "riverside" } }), { audience: AUD })).tenant, "riverside");
});

test("no token, or not a bearer token", async () => {
  await refused(verifier()(undefined, { audience: AUD }), /Missing bearer/);
  await refused(verifier()("Basic abc", { audience: AUD }), /Missing bearer/);
  await refused(verifier()("Bearer abc.def", { audience: AUD }), /Not a signed JWT/);
});

test("alg none and HMAC are refused", async () => {
  const now = Math.floor(Date.now() / 1000);
  const claims = { iss: ISS, aud: AUD, iat: now, exp: now + 60, jti: randomUUID() };
  const none = `Bearer ${b64({ alg: "none", typ: "JWT", kid: "ec-1" })}.${b64(claims)}.`;
  await refused(verifier()(none, { audience: AUD }), /Algorithm none/);
  const input = `${b64({ alg: "HS256", typ: "JWT", kid: "ec-1" })}.${b64(claims)}`;
  const hs = `Bearer ${input}.${createHmac("sha256", "secret").update(input).digest("base64url")}`;
  await refused(verifier()(hs, { audience: AUD }), /Algorithm HS256/);
});

test("an unknown issuer, or a jku that is not the issuer's, is refused", async () => {
  await refused(verifier()(token({ claims: { iss: "http://evil.example" } }), { audience: AUD }), /Unknown issuer/);
  await refused(verifier()(token({ header: { jku: "http://evil.example/jwks.json" } }), { audience: AUD }), /jku does not match/);
});

test("a token signed with another key is refused", async () => {
  await refused(verifier()(token({ key: other }), { audience: AUD }), /Bad signature/);
});

test("an unknown kid makes the service fetch the key set again before refusing", async () => {
  const check = verifier();
  await refused(check(token({ header: { kid: "rotated" } }), { audience: AUD }), /No key rotated/);
  assert.equal(check.fetches(), 2);
});

test("a token for another endpoint is refused", async () => {
  await refused(verifier()(token(), { audience: `${AUD}/feedback` }), /not http/);
});

test("expired, future and long-lived tokens are refused", async () => {
  const now = Math.floor(Date.now() / 1000);
  await refused(verifier()(token({ claims: { iat: now - 900, exp: now - 600 } }), { audience: AUD }), /expired/);
  await refused(verifier()(token({ claims: { iat: now + 600, exp: now + 900 } }), { audience: AUD }), /future/);
  await refused(verifier()(token({ claims: { exp: now + 3600 } }), { audience: AUD }), /too long/);
});

test("a token without jti, or sent twice, is refused", async () => {
  await refused(verifier()(token({ claims: { jti: undefined } }), { audience: AUD }), /jti/);
  const check = verifier();
  const once = token();
  await check(once, { audience: AUD });
  await refused(check(once, { audience: AUD }), /already used/);
});

test("ES256 from a P-256 key is accepted; an RSA algorithm on an EC key is not", async () => {
  assert.equal((await verifier()(token({ alg: "ES256", key: ec256 }), { audience: AUD })).iss, ISS);
  await refused(verifier()(token({ alg: "RS256", key: rsa, header: { kid: "ec-1" } }), { audience: AUD }), /not a RSA key/);
});
