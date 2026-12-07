import type { JsonValue } from "../api/json-value.ts";
import type { EnrollmentOptions } from "./enrollment-options.ts";
import type { EnrollmentSite } from "./enrollment-site.ts";
import type { EnrollmentStatus } from "./enrollment-status.ts";

function record(value: JsonValue): { readonly [key: string]: JsonValue } {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? value as { readonly [key: string]: JsonValue }
    : {};
}

function readSite(value: JsonValue): EnrollmentSite | null {
  const site = record(value);
  const siteId = site["siteId"];
  const displayName = site["displayName"];
  return typeof siteId === "string" && typeof displayName === "string" ? { siteId, displayName } : null;
}

export function readOptions(value: JsonValue): EnrollmentOptions | null {
  const options = record(value);
  const displayName = options["displayName"];
  const sites = options["sites"];
  if (typeof displayName !== "string" || !Array.isArray(sites)) {
    return null;
  }
  const supported = (sites as readonly JsonValue[]).map(readSite).filter((site) => site !== null);
  return supported.length > 0 ? { displayName, sites: supported } : null;
}

export function enrollmentPhase(value: JsonValue): "InProgress" | "Completed" | "Rejected" | null {
  const status = record(value)["enrollmentStatus"];
  return status === "InProgress" || status === "Completed" || status === "Rejected" ? status : null;
}

export function enrollmentRejection(value: JsonValue): EnrollmentStatus {
  const reason = record(value)["reasonCode"];
  return { kind: "rejected", reason: reason === "TENANT_NOT_ACCEPTING"
    ? "Esta iglesia ya no recibe inscripciones."
    : "No se pudo confirmar el alta. Revisa tus datos e inténtalo de nuevo." };
}

export function readMembership(value: JsonValue): EnrollmentStatus | null {
  const member = record(value);
  const status = member["membershipStatus"];
  const siteId = member["primarySiteId"];
  return typeof status === "string" && (typeof siteId === "string" || siteId === null)
    ? { kind: "member", status, siteId }
    : null;
}
