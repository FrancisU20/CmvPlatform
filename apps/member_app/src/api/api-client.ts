import type { ApiResult } from "./api-result.ts";
import type { CommandOptions } from "./command-options.ts";
import { HttpHeader } from "./http-header.ts";
import type { JsonValue } from "./json-value.ts";
import { normalizeProblem } from "./normalize-problem.ts";
import type { RequestCredentials } from "./request-credentials.ts";

const JSON_MEDIA_TYPE = "application/json";
const NO_CONTENT = 204;

export interface ApiClientDependencies {
  readonly baseUrl: string;
  readonly credentials: RequestCredentials;
  readonly newIdempotencyKey: () => string;
  readonly fetcher: typeof fetch;
}

export interface ApiClient {
  get(path: string): Promise<ApiResult<JsonValue>>;
  send(method: "POST" | "PUT" | "DELETE", path: string, body: JsonValue, options: CommandOptions): Promise<ApiResult<JsonValue>>;
}

async function toResult(response: Response): Promise<ApiResult<JsonValue>> {
  const body = await response.text();
  if (!response.ok) {
    return { ok: false, problem: normalizeProblem({ status: response.status, headers: response.headers, body }) };
  }
  return { ok: true, value: response.status === NO_CONTENT || body === "" ? null : (JSON.parse(body) as JsonValue) };
}

function commandHeaders(options: CommandOptions, newIdempotencyKey: () => string): Record<string, string> {
  return {
    [HttpHeader.CONTENT_TYPE]: JSON_MEDIA_TYPE,
    ...(options.idempotent ? { [HttpHeader.IDEMPOTENCY_KEY]: options.idempotencyKey ?? newIdempotencyKey() } : {}),
    ...(options.csrfToken === undefined ? {} : { [HttpHeader.CSRF_TOKEN]: options.csrfToken }),
  };
}

export function createApiClient(dependencies: ApiClientDependencies): ApiClient {
  const { fetcher } = dependencies;
  const request = async (path: string, init: RequestInit): Promise<ApiResult<JsonValue>> => {
    const authorization = await dependencies.credentials.authorizationHeaders();
    const response = await fetcher(`${dependencies.baseUrl}${path}`, {
      ...init,
      credentials: dependencies.credentials.fetchCredentials,
      headers: {
        [HttpHeader.ACCEPT]: JSON_MEDIA_TYPE,
        ...authorization,
        ...(init.headers as Record<string, string> | undefined),
      },
    });
    return toResult(response);
  };
  return {
    get: (path) => request(path, { method: "GET" }),
    send: (method, path, body, options) =>
      request(path, { method, body: JSON.stringify(body), headers: commandHeaders(options, dependencies.newIdempotencyKey) }),
  };
}
