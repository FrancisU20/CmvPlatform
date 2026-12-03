import assert from "node:assert/strict";
import { test } from "node:test";

import { createApiClient } from "../src/api/api-client.ts";

const IDEMPOTENCY_KEY = "6f1b8d0e-0000-4000-8000-000000000061";

function recordingFetch(response: Response) {
  const calls: { url: string; init: RequestInit }[] = [];
  const fetcher: typeof fetch = (input, init) => {
    calls.push({ url: input instanceof Request ? input.url : input.toString(), init: init ?? {} });
    return Promise.resolve(response);
  };
  return { calls, fetcher };
}

void test("send_webCommand_sendsCookieCsrfAndIdempotencyKey", async () => {
  const { calls, fetcher } = recordingFetch(new Response(null, { status: 204 }));
  const client = createApiClient({
    baseUrl: "",
    credentials: { fetchCredentials: "same-origin", authorizationHeaders: () => Promise.resolve({}) },
    newIdempotencyKey: () => IDEMPOTENCY_KEY,
    fetcher,
  });

  const result = await client.send("POST", "/web/invitations/abc/accept", {}, { idempotent: true, csrfToken: "k1.mac" });

  assert.deepEqual(result, { ok: true, value: null });
  assert.equal(calls.at(0)?.init.credentials, "same-origin");
  assert.deepEqual(calls.at(0)?.init.headers, {
    accept: "application/json",
    "content-type": "application/json",
    "idempotency-key": IDEMPOTENCY_KEY,
    "x-csrf-token": "k1.mac",
  });
});

void test("get_mobileRequestRejectedByGateway_returnsNormalizedProblem", async () => {
  const { calls, fetcher } = recordingFetch(
    new Response(JSON.stringify({ message: "Unauthorized" }), { status: 401, headers: { "apigw-requestid": "req-1" } }),
  );
  const client = createApiClient({
    baseUrl: "https://cmv-dev-api.cmvplatform.example",
    credentials: { fetchCredentials: "omit", authorizationHeaders: () => Promise.resolve({ authorization: "Bearer t" }) },
    newIdempotencyKey: () => IDEMPOTENCY_KEY,
    fetcher,
  });

  const result = await client.get("/m/session");

  assert.equal(calls.at(0)?.url, "https://cmv-dev-api.cmvplatform.example/m/session");
  assert.deepEqual(calls.at(0)?.init.headers, { accept: "application/json", authorization: "Bearer t" });
  assert.equal(result.ok ? "" : result.problem.code, "GATEWAY_UNAUTHORIZED");
});

void test("get_nativeFetchRejectsForeignReceiver_callsFetcherWithoutReceiver", async () => {
  const receivers: unknown[] = [];
  const fetcher = function (this: unknown): Promise<Response> {
    receivers.push(this);
    return Promise.resolve(new Response(null, { status: 204 }));
  } as typeof fetch;
  const client = createApiClient({
    baseUrl: "",
    credentials: { fetchCredentials: "same-origin", authorizationHeaders: () => Promise.resolve({}) },
    newIdempotencyKey: () => IDEMPOTENCY_KEY,
    fetcher,
  });

  await client.get("/web/session");

  assert.deepEqual(receivers, [undefined]);
});
