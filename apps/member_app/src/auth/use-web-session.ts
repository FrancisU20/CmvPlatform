import { useCallback, useEffect, useMemo, useState } from "react";

import { createApiClient } from "../api/api-client.ts";
import type { CommandOptions } from "../api/command-options.ts";
import { readLogoutUrl } from "./read-logout-url.ts";
import { readSession, type SessionPayload } from "./read-session.ts";
import type { SessionActions } from "./session-actions.ts";
import type { SessionStatus } from "./session-status.ts";

function csrfOptions(session: SessionPayload | null): CommandOptions {
  return session?.csrfToken === undefined ? { idempotent: false } : { idempotent: false, csrfToken: session.csrfToken };
}

export function useWebSession(): { status: SessionStatus; actions: SessionActions } {
  const [status, setStatus] = useState<SessionStatus>({ kind: "loading" });
  const [session, setSession] = useState<SessionPayload | null>(null);
  const client = useMemo(
    () =>
      createApiClient({
        baseUrl: "",
        credentials: { fetchCredentials: "same-origin", authorizationHeaders: () => Promise.resolve({}) },
        newIdempotencyKey: () => crypto.randomUUID(),
        fetcher: fetch,
      }),
    [],
  );
  const refresh = useCallback(async () => {
    const outcome = readSession(await client.get("/web/session"));
    setStatus(outcome.status);
    setSession(outcome.session);
  }, [client]);
  useEffect(() => {
    void refresh();
  }, [refresh]);
  const actions: SessionActions = {
    signIn: () => {
      window.location.assign("/auth/login");
      return Promise.resolve();
    },
    signOut: async () => {
      const result = await client.send("POST", "/auth/logout", null, csrfOptions(session));
      const logoutUrl = readLogoutUrl(result);
      if (logoutUrl === null) {
        setStatus(result.ok ? { kind: "signedOut" } : { kind: "signedOut", problemCode: result.problem.code });
        return;
      }
      window.location.assign(logoutUrl);
    },
    signOutEverywhere: async () => {
      const result = await client.send("POST", "/web/session/revoke-all", null, csrfOptions(session));
      if (!result.ok) {
        setStatus({ kind: "signedOut", problemCode: result.problem.code });
        return;
      }
      await refresh();
    },
  };
  return { status, actions };
}
