export interface CommandOptions {
  readonly idempotent: boolean;
  readonly csrfToken?: string;
}
