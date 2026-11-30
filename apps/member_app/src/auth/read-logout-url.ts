import type { ApiResult } from "../api/api-result.ts";
import type { JsonValue } from "../api/json-value.ts";

export function readLogoutUrl(result: ApiResult<JsonValue>): string | null {
  if (!result.ok || typeof result.value !== "object" || result.value === null || Array.isArray(result.value)) {
    return null;
  }
  const logoutUrl = (result.value as { readonly [key: string]: JsonValue })["logoutUrl"];
  return typeof logoutUrl === "string" ? logoutUrl : null;
}
