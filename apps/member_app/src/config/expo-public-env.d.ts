declare namespace NodeJS {
  interface ProcessEnv {
    readonly EXPO_PUBLIC_MOBILE_API_BASE_URL?: string;
    readonly EXPO_PUBLIC_COGNITO_ISSUER?: string;
    readonly EXPO_PUBLIC_MOBILE_CLIENT_ID?: string;
    readonly EXPO_PUBLIC_WEB_LOGOUT_URL?: string;
  }
}
