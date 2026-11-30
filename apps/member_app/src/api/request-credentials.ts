import type { FetchCredentialsMode } from "./fetch-credentials-mode.ts";

export interface RequestCredentials {
  readonly fetchCredentials: FetchCredentialsMode;
  authorizationHeaders(): Promise<Readonly<Record<string, string>>>;
}
