import type { ApiResult } from "../api/api-result.ts";
import type { JsonValue } from "../api/json-value.ts";
import type { SessionStatus } from "./session-status.ts";

export interface SessionPayload {
  readonly expiresAt: string;
  readonly csrfToken?: string;
}

function asSession(value: JsonValue): SessionPayload | null {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return null;
  }
  const record = value as { readonly [key: string]: JsonValue };
  const expiresAt = record["expiresAt"];
  const csrfToken = record["csrfToken"];
  if (typeof expiresAt !== "string") {
    return null;
  }
  return typeof csrfToken === "string" ? { expiresAt, csrfToken } : { expiresAt };
}

export function readSession(result: ApiResult<JsonValue>): { status: SessionStatus; session: SessionPayload | null } {
  if (!result.ok) {
    return { status: { kind: "signedOut", problemCode: result.problem.code }, session: null };
  }
  const session = asSession(result.value);
  return session === null
    ? { status: { kind: "signedOut" }, session: null }
    : { status: { kind: "signedIn", expiresAt: session.expiresAt }, session };
}
