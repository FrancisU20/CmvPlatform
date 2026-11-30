export interface RawResponse {
  readonly status: number;
  readonly headers: Headers;
  readonly body: string;
}
