export type EnrollmentStatus =
  | { readonly kind: "ready" | "pending" }
  | { readonly kind: "rejected"; readonly reason: string }
  | { readonly kind: "member"; readonly siteId: string | null; readonly status: string };
