declare namespace NodeJS {
  interface ProcessEnv {
    readonly EXPO_PUBLIC_MOBILE_API_BASE_URL?: string;
    readonly EXPO_PUBLIC_DEFAULT_TENANT_ID?: string;
  }
}
