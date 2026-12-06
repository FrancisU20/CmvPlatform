export type SessionStatus =
  | { readonly kind: "loading" }
  | { readonly kind: "signedOut"; readonly problemCode?: string; readonly loginFailed?: boolean }
  | { readonly kind: "signedIn"; readonly expiresAt: string };
