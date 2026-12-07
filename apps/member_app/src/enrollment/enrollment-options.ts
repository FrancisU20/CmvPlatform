import type { EnrollmentSite } from "./enrollment-site.ts";

export interface EnrollmentOptions {
  readonly displayName: string;
  readonly sites: readonly EnrollmentSite[];
}
