import type { SessionStatus } from "./session-status.ts";

export const LOGIN_ERROR_PARAMETER = "loginError";

export function hasLoginError(search: string): boolean {
  return new URLSearchParams(search).has(LOGIN_ERROR_PARAMETER);
}

export function withLoginError(status: SessionStatus, search: string): SessionStatus {
  const problemCode = new URLSearchParams(search).get(LOGIN_ERROR_PARAMETER);
  if (status.kind !== "signedOut" || problemCode === null) {
    return status;
  }
  return { kind: "signedOut", problemCode, loginFailed: true };
}
