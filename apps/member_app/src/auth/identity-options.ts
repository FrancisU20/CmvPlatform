import type { CommandOptions } from "../api/command-options.ts";
import { isWeb, publicMemberApi } from "./member-api.ts";

export async function identityOptions(): Promise<CommandOptions> {
  if (!isWeb) {
    return { idempotent: false };
  }
  const response = await publicMemberApi.get("/web/auth/bootstrap");
  if (!response.ok || typeof response.value !== "object" || response.value === null || Array.isArray(response.value)) {
    throw Error("Identity bootstrap unavailable");
  }
  const csrfToken = (response.value as { readonly csrfToken?: string }).csrfToken;
  if (typeof csrfToken !== "string" || csrfToken === "") {
    throw Error("Identity challenge unavailable");
  }
  return { idempotent: false, csrfToken };
}
