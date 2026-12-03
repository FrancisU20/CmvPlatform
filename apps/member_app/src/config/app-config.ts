export interface AppConfig {
  readonly mobileApiBaseUrl: string;
  readonly cognitoIssuer: string;
  readonly mobileClientId: string;
}

export const appConfig: AppConfig = {
  mobileApiBaseUrl: process.env.EXPO_PUBLIC_MOBILE_API_BASE_URL ?? "https://cmv-dev-api.cmvplatform.example",
  cognitoIssuer: process.env.EXPO_PUBLIC_COGNITO_ISSUER ?? "",
  mobileClientId: process.env.EXPO_PUBLIC_MOBILE_CLIENT_ID ?? "",
};
