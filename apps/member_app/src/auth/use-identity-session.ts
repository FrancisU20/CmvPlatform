import { useCallback, useEffect, useState } from "react";

import type { JsonValue } from "../api/json-value.ts";
import { IdentityAction } from "./identity-action.ts";
import { identityOptions } from "./identity-options.ts";
import { createMemberApi, identityPath, isWeb, publicMemberApi, sessionPath } from "./member-api.ts";
import { clearLegacyMobileTokens, clearMobileTokens, getMobileHeaders, loadMobileTokens, saveMobileTokens } from "./mobile-token-vault.ts";
import { parseMobileTokens } from "./parse-mobile-tokens.ts";
import { readSession, type SessionPayload } from "./read-session.ts";

const api = createMemberApi(() => isWeb ? Promise.resolve({}) : getMobileHeaders());
const unavailable = "IDENTITY_PROVIDER_UNAVAILABLE";

export function useIdentitySession() {
  const [session, setSession] = useState<SessionPayload | null>(null);
  const [loading, setLoading] = useState(true);

  const readActiveSession = useCallback(async () => {
    const current = readSession(await api.get(sessionPath));
    setSession(current);
    return current;
  }, []);

  useEffect(() => {
    const setup = isWeb ? Promise.resolve() : clearLegacyMobileTokens();
    void setup.then(readActiveSession).catch(() => { setSession(null); }).finally(() => { setLoading(false); });
  }, [readActiveSession]);

  async function submit(action: IdentityAction, body: JsonValue): Promise<string | null> {
    try {
      const result = await publicMemberApi.send("POST", `${identityPath}/${action}`, body, await identityOptions());
      if (!result.ok) {
        return result.problem.code;
      }
      if (action !== IdentityAction.LOGIN) {
        return null;
      }
      if (!isWeb) {
        const tokens = parseMobileTokens(result.value);
        if (tokens === null) {
          return unavailable;
        }
        await saveMobileTokens(tokens);
      }
      return await readActiveSession() === null ? unavailable : null;
    } catch {
      return unavailable;
    }
  }

  async function signOut(everywhere: boolean): Promise<boolean> {
    try {
      if (isWeb || everywhere) {
        const operation = everywhere ? "revoke-all" : "logout";
        const result = await api.send(
          "POST", `${sessionPath}/${operation}`, null, { idempotent: false, ...(session?.csrfToken === undefined ? {} : { csrfToken: session.csrfToken }) },
        );
        if (!result.ok && (everywhere || result.problem.status !== 401)) {
          return false;
        }
      } else {
        const tokens = await loadMobileTokens();
        if (tokens !== null) {
          const result = await publicMemberApi.send(
            "POST", `${identityPath}/logout`, { refreshToken: tokens.refreshToken }, { idempotent: false },
          );
          if (!result.ok && result.problem.status !== 401) {
            return false;
          }
        }
      }
      if (!isWeb) {
        await clearMobileTokens();
      }
      setSession(null);
      return true;
    } catch {
      return false;
    }
  }

  return { session, loading, api, submit, signOut };
}
