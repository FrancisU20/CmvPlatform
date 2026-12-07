export interface AppConfig {
  readonly mobileApiBaseUrl: string;
  readonly defaultTenantId: string;
}

export const appConfig: AppConfig = {
  mobileApiBaseUrl: process.env.EXPO_PUBLIC_MOBILE_API_BASE_URL ?? "https://cmv-dev-api.cmvplatform.example",
  defaultTenantId: process.env.EXPO_PUBLIC_DEFAULT_TENANT_ID ?? "",
};
