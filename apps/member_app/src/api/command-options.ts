export interface CommandOptions {
  readonly idempotent: boolean;
  readonly idempotencyKey?: string;
  readonly csrfToken?: string;
}
