"""A small CDS Hooks 2.0 client: what an EHR does to call CDS services.

It finds services (discovery), fills their prefetch from a FHIR server, signs a JWT for each
call, sends the hook, and applies the suggestion a user accepts. It sends feedback too.
Only requests and cryptography are needed.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


# --- Signing keys -------------------------------------------------------------------------

class ClientKey:
    """An ES384 key pair. The private half signs tokens; the public half is published as a JWK Set."""

    def __init__(self, private_key: ec.EllipticCurvePrivateKey):
        self.private_key = private_key
        numbers = private_key.public_key().public_numbers()
        self.public_jwk = {
            "kty": "EC", "crv": "P-384",
            "x": b64url(numbers.x.to_bytes(48, "big")),
            "y": b64url(numbers.y.to_bytes(48, "big")),
        }
        # The key id is the key's RFC 7638 thumbprint, so it changes when the key does.
        canonical = json.dumps({k: self.public_jwk[k] for k in ("crv", "kty", "x", "y")}, separators=(",", ":"))
        self.kid = b64url(hashlib.sha256(canonical.encode()).digest())

    @classmethod
    def load_or_create(cls, path: Path) -> "ClientKey":
        if path.exists():
            return cls(serialization.load_pem_private_key(path.read_bytes(), password=None))
        key = ec.generate_private_key(ec.SECP384R1())
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
        path.chmod(0o600)
        return cls(key)

    def jwks(self) -> dict:
        return {"keys": [{**self.public_jwk, "kid": self.kid, "alg": "ES384", "use": "sig"}]}

    def sign(self, header: dict, claims: dict) -> str:
        signing_input = f"{b64url(json.dumps(header).encode())}.{b64url(json.dumps(claims).encode())}"
        der = self.private_key.sign(signing_input.encode(), ec.ECDSA(hashes.SHA384()))
        r, s = decode_dss_signature(der)   # JWS wants r and s side by side, 48 bytes each for P-384
        return f"{signing_input}.{b64url(r.to_bytes(48, 'big') + s.to_bytes(48, 'big'))}"


def serve_jwks(key: ClientKey, port: int) -> ThreadingHTTPServer:
    """Publish the public key at http://localhost:{port}/.well-known/jwks.json, in a background thread."""
    body = json.dumps(key.jwks()).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/.well-known/jwks.json":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# --- The client ---------------------------------------------------------------------------

class CdsClient:
    def __init__(self, cds_base: str, *, fhir_server: str, key: ClientKey, iss: str,
                 fhir_authorization: dict | None = None, tenant: str | None = None):
        self.cds_base = cds_base.rstrip("/")
        self.fhir_server = fhir_server.rstrip("/")
        self.key = key
        self.iss = iss
        self.fhir_authorization = fhir_authorization
        self.tenant = tenant
        self.services: list[dict] = []
        self.sent: list[tuple[str, str]] = []   # (service id, hookInstance) of each call, for checking

    # A fresh token for every request, with the endpoint it is for as the audience.
    def token(self, audience: str, *, lifetime: int = 300, **overrides) -> str:
        now = int(time.time())
        header = {"alg": "ES384", "typ": "JWT", "kid": self.key.kid, "jku": f"{self.iss}/.well-known/jwks.json"}
        claims = {"iss": self.iss, "aud": audience, "iat": now, "exp": now + lifetime, "jti": str(uuid.uuid4())}
        if self.tenant:
            claims["tenant"] = self.tenant
        claims.update(overrides)
        return self.key.sign(header, claims)

    def discover(self) -> list[dict]:
        r = requests.get(f"{self.cds_base}/cds-services", timeout=10)
        r.raise_for_status()
        self.services = r.json()["services"]
        return self.services

    def services_for(self, hook: str) -> list[dict]:
        return [s for s in self.services if s["hook"] == hook]

    # Prefetch -----------------------------------------------------------------------------

    @staticmethod
    def render(template: str, context: dict) -> str:
        user = re.match(r"^(Practitioner|PractitionerRole|Patient|RelatedPerson)/(.+)$", context.get("userId", ""))
        tokens = {}
        if user:
            kind = {"Practitioner": "userPractitionerId", "PractitionerRole": "userPractitionerRoleId",
                    "Patient": "userPatientId", "RelatedPerson": "userRelatedPersonId"}[user.group(1)]
            tokens[kind] = user.group(2)

        def fill(m):
            name = m.group(1)
            value = context.get(name[8:]) if name.startswith("context.") else tokens.get(name)
            if value is None or isinstance(value, (dict, list)):
                raise KeyError(m.group(0))
            return str(value)
        return re.sub(r"\{\{\s*([\w.]+)\s*\}\}", fill, template)

    def fhir_get(self, query: str, max_pages: int = 5):
        """Read a query from the FHIR server. For a search, follow "next" links for up to max_pages
        pages, as the service does, so a template gives the same data whoever runs it. _count is a
        page size, not a limit. Links are followed only on this FHIR server."""
        headers = {"Accept": "application/fhir+json", "Cache-Control": "no-cache"}
        if self.fhir_authorization:
            headers["Authorization"] = f"Bearer {self.fhir_authorization['access_token']}"
        r = requests.get(f"{self.fhir_server}/{query.replace('|', '%7C')}", headers=headers, timeout=10)
        r.raise_for_status()
        first = page = r.json()
        if first.get("resourceType") != "Bundle":
            return first
        entries = list(first.get("entry", []))
        for _ in range(max_pages - 1):
            nxt = next((l["url"] for l in page.get("link", []) if l.get("relation") == "next"), None)
            if not nxt:
                break
            if not (nxt == self.fhir_server or nxt.startswith(self.fhir_server + "/") or nxt.startswith(self.fhir_server + "?")):
                raise requests.RequestException(f"next link off the FHIR server: {nxt}")
            r = requests.get(nxt, headers=headers, timeout=10)
            r.raise_for_status()
            page = r.json()
            entries += page.get("entry", [])
        return {**first, "entry": entries, "link": []}

    def prefetch(self, service: dict, context: dict) -> dict:
        """Fill each template we can. A read that finds nothing is sent as null ("there is no data").
        A template we cannot fill, or whose query fails, is left out, and the service fetches it."""
        out = {}
        for key, template in (service.get("prefetch") or {}).items():
            try:
                out[key] = self.fhir_get(self.render(template, context))
            except requests.HTTPError as error:
                if error.response is not None and error.response.status_code == 404:
                    out[key] = None
            except (KeyError, requests.RequestException):
                pass
        return out

    # Calling ------------------------------------------------------------------------------

    def request_body(self, service: dict, context: dict, *, prefetch: bool = True, send_fhir_server: bool = True,
                     hook_instance: str | None = None) -> dict:
        body = {"hookInstance": hook_instance or str(uuid.uuid4()), "hook": service["hook"], "context": context}
        if send_fhir_server:
            body["fhirServer"] = self.fhir_server
            if self.fhir_authorization:
                body["fhirAuthorization"] = self.fhir_authorization
        if prefetch:
            body["prefetch"] = self.prefetch(service, context)
        return body

    def post(self, path: str, body: dict, *, token: str | None = None) -> requests.Response:
        url = f"{self.cds_base}{path}"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token or self.token(url)}"}
        # Real EHRs wait a second or two at most. This one waits longer, because the first call
        # after the service or the FHIR server starts can take a few seconds (Part 17).
        return requests.post(url, data=json.dumps(body), headers=headers, timeout=10)

    def call(self, service: dict, context: dict, **options) -> dict:
        body = self.request_body(service, context, **options)
        self.sent.append((service["id"], body["hookInstance"]))
        r = self.post(f"/cds-services/{service['id']}", body)
        if r.status_code != 200:
            raise RuntimeError(f"{service['id']} answered {r.status_code}: {r.text[:300]}")
        return r.json()

    def fire(self, hook: str, context: dict, **options) -> list[tuple[dict, dict]]:
        """Call every service for a hook. Returns (service, response) pairs. One failing service does not stop the rest.
        This client gives every service called for one event the same hookInstance. The specification
        does not require that, so a service must not rely on it."""
        instance = str(uuid.uuid4())
        results = []
        for service in self.services_for(hook):
            try:
                results.append((service, self.call(service, context, hook_instance=instance, **options)))
            except Exception as error:  # an EHR carries on without a service that fails
                print(f"  ({service['id']} did not answer: {error})")
        return results

    # Feedback -----------------------------------------------------------------------------

    def feedback(self, service: dict, card: dict, *, accepted: list[dict] | None = None,
                 override: dict | None = None, comment: str | None = None) -> requests.Response:
        item = {"card": card["uuid"], "outcomeTimestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if accepted:
            item["outcome"] = "accepted"
            item["acceptedSuggestions"] = [{"id": s["uuid"]} for s in accepted]
        else:
            item["outcome"] = "overridden"
            if override or comment:
                item["overrideReason"] = {**({"reason": override} if override else {}),
                                          **({"userComment": comment} if comment else {})}
        return self.post(f"/cds-services/{service['id']}/feedback", {"feedback": [item]})


# --- Applying actions ---------------------------------------------------------------------

# The concrete resource types of FHIR R4 (4.0.1), from the StructureDefinitions in the
# hl7.fhir.r4.core package. A resourceType a service sends becomes part of a URL on the FHIR
# server, so only one of these names is accepted.
FHIR_R4_TYPES = frozenset("""
    Account ActivityDefinition AdverseEvent AllergyIntolerance Appointment AppointmentResponse
    AuditEvent Basic Binary BiologicallyDerivedProduct BodyStructure Bundle CapabilityStatement
    CarePlan CareTeam CatalogEntry ChargeItem ChargeItemDefinition Claim ClaimResponse
    ClinicalImpression CodeSystem Communication CommunicationRequest CompartmentDefinition
    Composition ConceptMap Condition Consent Contract Coverage CoverageEligibilityRequest
    CoverageEligibilityResponse DetectedIssue Device DeviceDefinition DeviceMetric DeviceRequest
    DeviceUseStatement DiagnosticReport DocumentManifest DocumentReference EffectEvidenceSynthesis
    Encounter Endpoint EnrollmentRequest EnrollmentResponse EpisodeOfCare EventDefinition Evidence
    EvidenceVariable ExampleScenario ExplanationOfBenefit FamilyMemberHistory Flag Goal
    GraphDefinition Group GuidanceResponse HealthcareService ImagingStudy Immunization
    ImmunizationEvaluation ImmunizationRecommendation ImplementationGuide InsurancePlan Invoice
    Library Linkage List Location Measure MeasureReport Media Medication MedicationAdministration
    MedicationDispense MedicationKnowledge MedicationRequest MedicationStatement MedicinalProduct
    MedicinalProductAuthorization MedicinalProductContraindication MedicinalProductIndication
    MedicinalProductIngredient MedicinalProductInteraction MedicinalProductManufactured
    MedicinalProductPackaged MedicinalProductPharmaceutical MedicinalProductUndesirableEffect
    MessageDefinition MessageHeader MolecularSequence NamingSystem NutritionOrder Observation
    ObservationDefinition OperationDefinition OperationOutcome Organization OrganizationAffiliation
    Parameters Patient PaymentNotice PaymentReconciliation Person PlanDefinition Practitioner
    PractitionerRole Procedure Provenance Questionnaire QuestionnaireResponse RelatedPerson
    RequestGroup ResearchDefinition ResearchElementDefinition ResearchStudy ResearchSubject
    RiskAssessment RiskEvidenceSynthesis Schedule SearchParameter ServiceRequest Slot Specimen
    SpecimenDefinition StructureDefinition StructureMap Subscription Substance SubstanceNucleicAcid
    SubstancePolymer SubstanceProtein SubstanceReferenceInformation SubstanceSourceMaterial
    SubstanceSpecification SupplyDelivery SupplyRequest Task TerminologyCapabilities TestReport
    TestScript ValueSet VerificationResult VisionPrescription
""".split())

# The guide's own list of FHIR R4 request resources that order care. The order-sign hook says
# only that draftOrders holds "FHIR request resources with a draft status" (naming
# MedicationRequest and ServiceRequest for R4); a suggestion that creates one of these gets a
# draft, whatever status it says.
ORDER_TYPES = {"MedicationRequest", "ServiceRequest", "DeviceRequest", "NutritionOrder", "VisionPrescription",
               "SupplyRequest", "CommunicationRequest"}
# What a system action may do here, unseen by anyone: create a record of these types, nothing else.
SYSTEM_ACTION_TYPES = {"DetectedIssue"}


class Refused(Exception):
    """An action this client will not carry out."""


class Chart:
    """The EHR's view of one patient. Orders stay here as drafts until the clinician signs them;
    other records a suggestion creates are written to the FHIR server. Nothing on the server is
    changed or deleted from a suggestion, and a system action may only record a DetectedIssue."""

    def __init__(self, client: CdsClient, patient_id: str, user_id: str):
        self.client = client
        self.patient_id = patient_id
        self.user_id = user_id
        self.drafts: dict[str, dict] = {}

    def context(self, hook: str) -> dict:
        context = {"userId": self.user_id, "patientId": self.patient_id}
        if hook == "order-sign":
            context["draftOrders"] = {"resourceType": "Bundle", "type": "collection",
                                      "entry": [{"resource": r} for r in self.drafts.values()]}
        return context

    def draft(self, resource: dict) -> dict:
        resource = {**resource, "id": resource.get("id") or f"draft-{uuid.uuid4().hex[:8]}", "status": "draft"}
        self.drafts[resource["id"]] = resource
        return resource

    @staticmethod
    def _is_draft_create(action: dict, system: bool) -> bool:
        """A create that joins the drafts: any order, and (from a suggestion) anything marked draft."""
        resource = action["resource"]
        return resource["resourceType"] in ORDER_TYPES or (not system and resource.get("status") == "draft")

    def check(self, action, *, system: bool = False, drafts: dict | None = None) -> None:
        """Raise Refused for an action this client does not allow; see the class's description.
        drafts: the draft orders to check against (accept passes the drafts as earlier actions leave them)."""
        drafts = self.drafts if drafts is None else drafts
        if not isinstance(action, dict):
            raise Refused("an action that is not an object")
        kind, resource = action.get("type"), action.get("resource")
        if kind in ("create", "update"):
            if not isinstance(resource, dict) or resource.get("resourceType") not in FHIR_R4_TYPES:
                raise Refused(f"a {kind} whose resourceType is not a FHIR R4 resource type")
        if system:
            if kind != "create" or resource["resourceType"] not in SYSTEM_ACTION_TYPES:
                shown = resource.get("resourceType") if isinstance(resource, dict) else action.get("resourceId")
                raise Refused(f"a system action may only create a {' or '.join(sorted(SYSTEM_ACTION_TYPES))}, not {kind} {shown}")
        elif kind == "create":
            pass
        elif kind == "update":
            current = drafts.get(resource.get("id")) if isinstance(resource.get("id"), str) else None
            if current is None or current["resourceType"] != resource["resourceType"]:
                raise Refused(f"update of {resource['resourceType']}/{resource.get('id')}, which is not a draft")
        elif kind == "delete":
            target = action.get("resourceId")
            resource_type, _, resource_id = target.partition("/") if isinstance(target, str) else ("", "", "")
            if resource_id not in drafts or drafts[resource_id]["resourceType"] != resource_type:
                raise Refused(f"delete of {target}, which is not a draft")
        else:
            raise Refused(f"unknown action type {kind}")

    def apply(self, action: dict, *, system: bool = False) -> str:
        """Carry out one action from a suggestion, or a system action. Returns what was done."""
        self.check(action, system=system)
        kind = action["type"]
        if kind == "create":
            resource = action["resource"]
            if self._is_draft_create(action, system):
                return f"drafted {resource['resourceType']}/{self.draft(resource)['id']}"
            r = requests.post(f"{self.client.fhir_server}/{resource['resourceType']}", json=resource,
                              headers={"Content-Type": "application/fhir+json"}, timeout=20)
            r.raise_for_status()
            return f"created {r.headers.get('Location', resource['resourceType']).split('/_history')[0].split('/fhir/')[-1]}"
        if kind == "update":
            resource = action["resource"]
            self.drafts[resource["id"]] = {**resource, "status": "draft"}
            return f"updated draft {resource['id']}"
        resource_id = action["resourceId"].partition("/")[2]
        del self.drafts[resource_id]
        return f"removed draft {resource_id}"

    def accept(self, suggestion: dict) -> list[str]:
        """Apply a suggestion's actions together: one refused action refuses the lot, and nothing is done.
        The actions are first checked in order against a copy of the drafts, each as the ones before
        it would leave them, so a suggestion that deletes a draft and then updates it is refused
        before anything changes."""
        actions = suggestion.get("actions", []) if isinstance(suggestion, dict) else None
        if not isinstance(actions, list):
            raise Refused("a suggestion with no list of actions")
        trial = dict(self.drafts)
        for action in actions:
            self.check(action, drafts=trial)
            if action["type"] == "delete":
                del trial[action["resourceId"].partition("/")[2]]
            elif action["type"] == "update" or (action["type"] == "create" and self._is_draft_create(action, False)
                                                and isinstance(action["resource"].get("id"), str)):
                trial[action["resource"]["id"]] = action["resource"]
        saved = dict(self.drafts)
        try:
            return [self.apply(a) for a in actions]
        except Exception:
            self.drafts = saved   # the drafts as they were; a record already written to the server stays
            raise

    def sign(self) -> list[str]:
        """Sign the drafts: they become active orders on the FHIR server."""
        done = []
        for resource in list(self.drafts.values()):
            body = {k: v for k, v in resource.items() if k != "id"}
            body["status"] = "active"
            r = requests.post(f"{self.client.fhir_server}/{resource['resourceType']}", json=body,
                              headers={"Content-Type": "application/fhir+json"}, timeout=20)
            r.raise_for_status()
            done.append(resource["resourceType"])
        self.drafts.clear()
        return done


# --- Showing cards ------------------------------------------------------------------------

MARK = {"critical": "!!", "warning": "! ", "info": "i "}


def safe_link(url: str) -> str | None:
    """A card's links come from a third party. Show only https links (and http to this computer,
    for the local examples), with the host spelled out, so a look-alike or javascript: link is
    never shown as something to click."""
    from urllib.parse import urlsplit
    parts = urlsplit(url or "")
    local = parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1")
    if parts.scheme != "https" and not local:
        return None
    return f"{url} [{parts.hostname}]"


def show(service: dict, response: dict) -> None:
    for n, card in enumerate(response.get("cards", []), 1):
        print(f"\n  [{MARK[card['indicator']]}] {card['summary']}")
        print(f"       {card['indicator'].upper()} from {card['source']['label']} (service {service['id']}, card {n})")
        if card.get("detail"):
            # detail is Markdown from the service. This client prints it as plain text; a client
            # that renders Markdown in a browser must sanitise it first, with raw HTML switched off.
            print(f"       {card['detail'].replace('**', '')}")
        for i, s in enumerate(card.get("suggestions", []), 1):
            star = " (recommended)" if s.get("isRecommended") else ""
            print(f"       {i}. {s['label']}{star}")
        for link in card.get("links", []):
            shown = safe_link(link.get("url", ""))
            print(f"       -> {link['label']}: {shown or '(link not shown: not https)'} ({link['type']})")
        if card.get("overrideReasons"):
            print("       Dismiss reasons: " + "; ".join(r["display"] for r in card["overrideReasons"]))
