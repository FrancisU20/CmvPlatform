import * as Crypto from "expo-crypto";
import { Platform } from "react-native";

import { createApiClient } from "../api/api-client.ts";
import { appConfig } from "../config/app-config.ts";

export const isWeb = Platform.OS === "web";
export const sessionPath = isWeb ? "/web/session" : "/m/session";
export const identityPath = isWeb ? "/web/auth" : "/m/auth";

export function createMemberApi(authorizationHeaders: () => Promise<Record<string, string>>) {
  return createApiClient({
    baseUrl: isWeb ? "" : appConfig.mobileApiBaseUrl,
    credentials: { fetchCredentials: isWeb ? "same-origin" : "omit", authorizationHeaders },
    newIdempotencyKey: () => Crypto.randomUUID(),
    fetcher: fetch,
  });
}

export const publicMemberApi = createMemberApi(() => Promise.resolve({}));
