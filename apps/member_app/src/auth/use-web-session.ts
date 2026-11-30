import { useCallback, useEffect, useMemo, useState } from "react";

import { createApiClient } from "../api/api-client.ts";
import { appConfig } from "../config/app-config.ts";
import { readSession, type SessionPayload } from "./read-session.ts";
import type { SessionActions } from "./session-actions.ts";
import type { SessionStatus } from "./session-status.ts";

function postForm(path: string, csrfToken: string | undefined): Promise<Response> {
  return fetch(path, {
    method: "POST",
    credentials: "same-origin",
    redirect: "manual",
    headers: csrfToken === undefined ? {} : { "x-csrf-token": csrfToken },
  });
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
      await postForm("/auth/logout", session?.csrfToken);
      window.location.assign(appConfig.webLogoutUrl);
    },
    signOutEverywhere: async () => {
      await postForm("/web/session/revoke-all", session?.csrfToken);
      await refresh();
    },
  };
  return { status, actions };
}
