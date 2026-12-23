// Small helpers for building CDS Hooks 2.0 cards, suggestions and actions.
import { randomUUID } from "node:crypto";

export const SOURCE = {
  label: "Riverside Clinic decision support (example)",
  url: "https://healthdataguides.com/cds-hooks/",
};

export const OVERRIDE_SYSTEM = "http://example.org/fhir/CodeSystem/cds-override-reasons";
export const reason = (code, display) => ({ system: OVERRIDE_SYSTEM, code, display });

/** A card. Required: summary (under 140 characters), indicator, source. */
export function card({ summary, indicator, detail, topic, suggestions, selectionBehavior, overrideReasons, links }) {
  if (summary.length >= 140) throw new Error(`Card summary is ${summary.length} characters; keep it under 140`);
  if (!["info", "warning", "critical"].includes(indicator)) throw new Error(`Bad indicator ${indicator}`);
  return {
    uuid: randomUUID(),
    summary,
    indicator,
    ...(detail && { detail }),
    source: { ...SOURCE, ...(topic && { topic }) },
    ...(suggestions?.length && { suggestions, selectionBehavior: selectionBehavior ?? "at-most-one" }),
    ...(overrideReasons?.length && { overrideReasons }),
    ...(links?.length && { links }),
  };
}

/** A suggestion: a label, and the actions the client takes if the user accepts it. */
export const suggestion = (label, actions, { isRecommended } = {}) => ({
  label, uuid: randomUUID(), ...(isRecommended !== undefined && { isRecommended }), actions,
});

export const create = (description, resource) => ({ type: "create", description, resource });
export const update = (description, resource) => ({ type: "update", description, resource });
export const remove = (description, resourceId) => ({ type: "delete", description, resourceId });

export const RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm";
export const medication = (code, display) => ({ coding: [{ system: RXNORM, code, display }], text: display });

/** "Practitioner/123" as a reference, if the user is one we can name as requester. */
export function requester(userId) {
  return /^(Practitioner|PractitionerRole)\//.test(userId ?? "") ? { reference: userId } : undefined;
}
