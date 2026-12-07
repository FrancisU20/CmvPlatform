import * as SecureStore from "expo-secure-store";

import type { JsonValue } from "../api/json-value.ts";
import { identityPath, publicMemberApi } from "./member-api.ts";
import type { MobileTokenSet } from "./mobile-token-set.ts";
import { parseMobileTokens } from "./parse-mobile-tokens.ts";

const VAULT_KEY = "cmv.member-session";
const REFRESH_LEEWAY_MS = 30_000;
const options = { keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY };
let pendingRefresh: Promise<MobileTokenSet | null> | null = null;
let sessionGeneration = 0;
let vaultMutation = Promise.resolve();

export async function loadMobileTokens(): Promise<MobileTokenSet | null> {
  const stored = await SecureStore.getItemAsync(VAULT_KEY, options);
  return stored === null ? null : parseMobileTokens(JSON.parse(stored) as JsonValue);
}

function updateVault(mutation: () => Promise<void>): Promise<void> {
  const updated = vaultMutation.then(mutation);
  vaultMutation = updated.catch(() => {});
  return updated;
}

function storeIfCurrent(tokens: MobileTokenSet, generation: number): Promise<void> {
  return updateVault(async () => {
    if (generation === sessionGeneration) {
      await SecureStore.setItemAsync(VAULT_KEY, JSON.stringify(tokens), options);
    }
  });
}

export function saveMobileTokens(tokens: MobileTokenSet): Promise<void> {
  sessionGeneration += 1;
  return storeIfCurrent(tokens, sessionGeneration);
}

export function clearMobileTokens(): Promise<void> {
  sessionGeneration += 1;
  return updateVault(() => SecureStore.deleteItemAsync(VAULT_KEY, options));
}

export async function clearLegacyMobileTokens(): Promise<void> {
  await Promise.all([SecureStore.deleteItemAsync("cmv.accessToken"), SecureStore.deleteItemAsync("cmv.refreshToken")]);
}

async function renew(tokens: MobileTokenSet, generation: number): Promise<MobileTokenSet | null> {
  const result = await publicMemberApi.send(
    "POST", `${identityPath}/refresh`, { refreshToken: tokens.refreshToken }, { idempotent: false },
  );
  if (generation !== sessionGeneration) {
    return null;
  }
  if (!result.ok) {
    if (result.problem.status === 401) {
      await clearMobileTokens();
    }
    return null;
  }
  const renewed = parseMobileTokens(result.value);
  if (renewed !== null) {
    await storeIfCurrent(renewed, generation);
  }
  return generation === sessionGeneration ? renewed : null;
}

export async function getMobileHeaders(): Promise<Record<string, string>> {
  const tokens = await loadMobileTokens();
  if (tokens === null) {
    return {};
  }
  if (Date.parse(tokens.expiresAt) - Date.now() > REFRESH_LEEWAY_MS) {
    return { authorization: `Bearer ${tokens.accessToken}` };
  }
  pendingRefresh ??= renew(tokens, sessionGeneration).finally(() => { pendingRefresh = null; });
  const renewed = await pendingRefresh;
  return renewed === null ? {} : { authorization: `Bearer ${renewed.accessToken}` };
}
