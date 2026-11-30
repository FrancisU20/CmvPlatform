export type SessionStatus =
  | { readonly kind: "loading" }
  | { readonly kind: "signedOut"; readonly problemCode?: string }
  | { readonly kind: "signedIn"; readonly expiresAt: string };
