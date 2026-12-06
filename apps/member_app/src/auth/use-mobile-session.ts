import * as AuthSession from "expo-auth-session";
import * as Crypto from "expo-crypto";
import * as SecureStore from "expo-secure-store";
import { useCallback, useEffect, useMemo, useState } from "react";

import { createApiClient } from "../api/api-client.ts";
import { GatewayProblemCode } from "../api/gateway-problem-code.ts";
import { appConfig } from "../config/app-config.ts";
import { readSession } from "./read-session.ts";
import type { SessionActions } from "./session-actions.ts";
import type { SessionStatus } from "./session-status.ts";

const ACCESS_TOKEN_KEY = "cmv.accessToken";
const REFRESH_TOKEN_KEY = "cmv.refreshToken";
const REDIRECT_URI = AuthSession.makeRedirectUri({ scheme: "cmvplatform", path: "auth/callback" });
const SCOPES = ["openid", "email", "profile"];
const LOGIN_FAILED = "LOGIN_REJECTED";

async function clearTokens(): Promise<void> {
  await SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY);
  await SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY);
}

export function useMobileSession(): { status: SessionStatus; actions: SessionActions } {
  const [status, setStatus] = useState<SessionStatus>({ kind: "loading" });
  const discovery = AuthSession.useAutoDiscovery(appConfig.cognitoIssuer);
  const [request, response, promptAsync] = AuthSession.useAuthRequest(
    { clientId: appConfig.mobileClientId, redirectUri: REDIRECT_URI, scopes: SCOPES, usePKCE: true },
    discovery,
  );
  const client = useMemo(
    () =>
      createApiClient({
        baseUrl: appConfig.mobileApiBaseUrl,
        credentials: {
          fetchCredentials: "omit",
          authorizationHeaders: async () => {
            const token = await SecureStore.getItemAsync(ACCESS_TOKEN_KEY);
            return token === null ? {} : { authorization: `Bearer ${token}` };
          },
        },
        newIdempotencyKey: () => Crypto.randomUUID(),
        fetcher: fetch,
      }),
    [],
  );
  const renewAccessToken = useCallback(async (): Promise<boolean> => {
    const refreshToken = await SecureStore.getItemAsync(REFRESH_TOKEN_KEY);
    if (!refreshToken || discovery === null) {
      return false;
    }
    try {
      const renewed = await AuthSession.refreshAsync({ clientId: appConfig.mobileClientId, refreshToken }, discovery);
      await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, renewed.accessToken);
      return true;
    } catch {
      await clearTokens();
      return false;
    }
  }, [discovery]);
  const refresh = useCallback(async () => {
    const first = readSession(await client.get("/m/session")).status;
    const expired = first.kind === "signedOut" && first.problemCode === GatewayProblemCode.UNAUTHORIZED;
    if (!expired || !(await renewAccessToken())) {
      setStatus(first);
      return;
    }
    setStatus(readSession(await client.get("/m/session")).status);
  }, [client, renewAccessToken]);
  useEffect(() => {
    void refresh();
  }, [refresh]);
  useEffect(() => {
    if (response?.type !== "success" || discovery === null || request?.codeVerifier === undefined) {
      return;
    }
    void AuthSession.exchangeCodeAsync(
      {
        clientId: appConfig.mobileClientId,
        code: response.params["code"] ?? "",
        redirectUri: REDIRECT_URI,
        extraParams: { code_verifier: request.codeVerifier },
      },
      discovery,
    )
      .then(async (tokens) => {
        await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, tokens.accessToken);
        await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, tokens.refreshToken ?? "");
        await refresh();
      })
      .catch(() => {
        setStatus({ kind: "signedOut", problemCode: LOGIN_FAILED, loginFailed: true });
      });
  }, [response, discovery, request, refresh]);
  const actions: SessionActions = {
    signIn: async () => {
      await promptAsync();
    },
    signOut: async () => {
      const refreshToken = await SecureStore.getItemAsync(REFRESH_TOKEN_KEY);
      if (refreshToken !== null && discovery !== null) {
        await AuthSession.revokeAsync({ token: refreshToken, clientId: appConfig.mobileClientId }, discovery);
      }
      await clearTokens();
      setStatus({ kind: "signedOut" });
    },
    signOutEverywhere: async () => {
      await client.send("POST", "/m/session/revoke-all", null, { idempotent: false });
      await clearTokens();
      setStatus({ kind: "signedOut" });
    },
  };
  return { status, actions };
}
