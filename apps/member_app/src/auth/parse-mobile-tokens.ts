import type { JsonValue } from "../api/json-value.ts";
import type { MobileTokenSet } from "./mobile-token-set.ts";

export function parseMobileTokens(value: JsonValue): MobileTokenSet | null {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return null;
  }
  const record = value as { readonly [key: string]: JsonValue };
  const accessToken = record["accessToken"];
  const refreshToken = record["refreshToken"];
  const expiresAt = record["expiresAt"];
  return typeof accessToken === "string" && accessToken !== "" && typeof refreshToken === "string" &&
      refreshToken !== "" && typeof expiresAt === "string" && Number.isFinite(Date.parse(expiresAt))
    ? { accessToken, refreshToken, expiresAt }
    : null;
}
