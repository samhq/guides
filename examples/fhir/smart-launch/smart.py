"""SMART App Launch, written out by hand, for the FHIR guide ("Launching an app with SMART").

Every step of the flow is a small function here, so you can read what a SMART
client library does for you: discovery, PKCE, the authorize URL, the code
exchange, the ID token check, refresh, and calls to the FHIR API with the token.

Requires: pip install requests cryptography
"""
import base64
import hashlib
import json
import secrets
import time
from urllib.parse import urlencode

import requests
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

TIMEOUT = 30


class SmartError(Exception):
    """Something in the SMART flow was not as the specification requires."""


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


# --- 1. Discovery -------------------------------------------------------------

def discover(iss: str) -> dict:
    """Read the server's SMART configuration from [iss]/.well-known/smart-configuration."""
    url = iss.rstrip("/") + "/.well-known/smart-configuration"
    response = requests.get(url, headers={"Accept": "application/json"}, timeout=TIMEOUT)
    if response.status_code != 200:
        raise SmartError(f"no SMART configuration at {url}: HTTP {response.status_code}")
    config = response.json()
    for field in ("authorization_endpoint", "token_endpoint"):
        if field not in config:
            raise SmartError(f"SMART configuration has no {field}")
    if "S256" not in config.get("code_challenge_methods_supported", []):
        raise SmartError("server does not support PKCE with S256")
    return config


# --- 2. The authorize request -------------------------------------------------

def pkce_pair() -> tuple[str, str]:
    """A PKCE code verifier, kept by the app, and its S256 challenge, sent to the server."""
    verifier = b64url(secrets.token_bytes(32))
    challenge = b64url(hashlib.sha256(verifier.encode()).digest())
    return verifier, challenge


def authorize_url(config: dict, *, client_id: str, redirect_uri: str, scope: str, aud: str,
                  state: str, code_challenge: str, nonce: str, launch: str | None = None) -> str:
    """The URL the browser is sent to, to log in and approve the app."""
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": scope,
        "state": state,
        "aud": aud,                       # the FHIR server the token is for: the iss
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "nonce": nonce,                   # echoed in the ID token
    }
    if launch:
        params["launch"] = launch         # EHR launch only: hand the EHR's context back
    return config["authorization_endpoint"] + "?" + urlencode(params)


# --- 3. The code exchange and refresh -----------------------------------------

def _token_request(config: dict, form: dict) -> dict:
    response = requests.post(config["token_endpoint"], data=form,
                             headers={"Accept": "application/json"}, timeout=TIMEOUT)
    if response.status_code != 200:
        raise SmartError(f"token endpoint refused: HTTP {response.status_code} {response.text[:300]}")
    token = response.json()
    if token.get("token_type", "").lower() != "bearer" or "access_token" not in token:
        raise SmartError("token response has no bearer access token")
    token["expires_at"] = time.time() + int(token.get("expires_in", 300))
    return token


def exchange_code(config: dict, *, code: str, code_verifier: str, client_id: str,
                  redirect_uri: str) -> dict:
    """Swap the authorization code for an access token. A public client sends no secret:
    the PKCE verifier proves it is the app that started the flow."""
    return _token_request(config, {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
        "client_id": client_id,
        "code_verifier": code_verifier,
    })


def refresh(config: dict, *, refresh_token: str, client_id: str) -> dict:
    """A new access token from a refresh token (needs the offline_access or online_access scope)."""
    return _token_request(config, {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": client_id,
    })


def check_scopes(token: dict, needed: set[str]) -> None:
    """The server may grant fewer scopes than the app asked for. Check before relying on them."""
    granted = set(token.get("scope", "").split())
    missing = needed - granted
    if missing:
        raise SmartError(f"scopes not granted: {' '.join(sorted(missing))}")


# --- 4. The ID token ----------------------------------------------------------

def verify_id_token(id_token: str, config: dict, *, client_id: str, nonce: str, iss: str) -> dict:
    """Check the OpenID Connect ID token: its signature against the server's published keys,
    then who issued it, who it is for, when it expires and the nonce. Returns its claims."""
    header_b64, payload_b64, signature_b64 = id_token.split(".")
    header = json.loads(b64url_decode(header_b64))
    claims = json.loads(b64url_decode(payload_b64))
    if header.get("alg") != "RS256":
        raise SmartError(f"unexpected ID token algorithm {header.get('alg')}")

    jwks_uri = config.get("jwks_uri") or requests.get(
        iss.rstrip("/") + "/.well-known/openid-configuration", timeout=TIMEOUT).json()["jwks_uri"]
    keys = requests.get(jwks_uri, timeout=TIMEOUT).json()["keys"]
    # Use the key the header names; a token without a kid may be signed by any RSA key.
    candidates = [k for k in keys if k.get("kty") == "RSA"
                  and ("kid" not in header or k.get("kid") == header["kid"])]
    for jwk in candidates:
        public_key = rsa.RSAPublicNumbers(
            int.from_bytes(b64url_decode(jwk["e"]), "big"),
            int.from_bytes(b64url_decode(jwk["n"]), "big"),
        ).public_key()
        try:
            public_key.verify(b64url_decode(signature_b64), f"{header_b64}.{payload_b64}".encode(),
                              padding.PKCS1v15(), hashes.SHA256())
            break
        except InvalidSignature:
            continue
    else:
        raise SmartError("ID token signature does not match any published key")

    if claims.get("iss") != iss:
        raise SmartError(f"ID token issuer {claims.get('iss')} is not {iss}")
    audience = claims.get("aud")
    if client_id not in (audience if isinstance(audience, list) else [audience]):
        raise SmartError("ID token is for another client")
    if claims.get("exp", 0) < time.time():
        raise SmartError("ID token has expired")
    if claims.get("nonce") != nonce:
        raise SmartError("ID token nonce does not match")
    return claims


# --- 5. The FHIR API, with the token ------------------------------------------

class Fhir:
    """Calls to the FHIR server, with the access token as a bearer token."""

    def __init__(self, base: str, access_token: str):
        self.base = base.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/fhir+json",
        })

    def get(self, path: str, **params) -> requests.Response:
        return self.session.get(f"{self.base}/{path}", params=params, timeout=TIMEOUT)

    def create(self, resource: dict) -> requests.Response:
        return self.session.post(f"{self.base}/{resource['resourceType']}", json=resource,
                                 headers={"Content-Type": "application/fhir+json"}, timeout=TIMEOUT)
