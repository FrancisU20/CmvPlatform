export interface AppConfig {
  readonly mobileApiBaseUrl: string;
  readonly cognitoIssuer: string;
  readonly mobileClientId: string;
  readonly webLogoutUrl: string;
}

export const appConfig: AppConfig = {
  mobileApiBaseUrl: process.env.EXPO_PUBLIC_MOBILE_API_BASE_URL ?? "https://cmv-dev-api.codelabs.com",
  cognitoIssuer: process.env.EXPO_PUBLIC_COGNITO_ISSUER ?? "",
  mobileClientId: process.env.EXPO_PUBLIC_MOBILE_CLIENT_ID ?? "",
  webLogoutUrl: process.env.EXPO_PUBLIC_WEB_LOGOUT_URL ?? "/",
};
