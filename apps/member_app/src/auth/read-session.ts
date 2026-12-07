import type { ApiResult } from "../api/api-result.ts";
import type { JsonValue } from "../api/json-value.ts";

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

export function readSession(result: ApiResult<JsonValue>): SessionPayload | null {
  return result.ok ? asSession(result.value) : null;
}
