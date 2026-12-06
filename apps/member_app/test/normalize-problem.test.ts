import assert from "node:assert/strict";
import { test } from "node:test";

import { normalizeProblem } from "../src/api/normalize-problem.ts";

const REQUEST_ID = "synthetic-apigw-1";

function gatewayResponse(status: number, body: string, contentType = "application/json"): Response {
  return new Response(body, { status, headers: { "content-type": contentType, "apigw-requestid": REQUEST_ID } });
}

async function normalized(response: Response) {
  return normalizeProblem({ status: response.status, headers: response.headers, body: await response.text() });
}

[
  { status: 401, message: "Unauthorized", code: "GATEWAY_UNAUTHORIZED" },
  { status: 404, message: "Not Found", code: "GATEWAY_ROUTE_NOT_FOUND" },
  { status: 413, message: "Request Entity Too Large", code: "GATEWAY_PAYLOAD_TOO_LARGE" },
  { status: 429, message: "Too Many Requests", code: "GATEWAY_THROTTLED" },
  { status: 500, message: "Internal Server Error", code: "GATEWAY_UNAVAILABLE" },
  { status: 503, message: "Service Unavailable", code: "GATEWAY_UNAVAILABLE" },
  { status: 504, message: "Endpoint request timed out", code: "GATEWAY_UNAVAILABLE" },
].forEach(({ status, message, code }) => {
  void test(`normalizeProblem_gateway${String(status)}_returnsStableCodeAndRequestId`, async () => {
    const problem = await normalized(gatewayResponse(status, JSON.stringify({ message })));

    assert.equal(problem.code, code);
    assert.equal(problem.status, status);
    assert.equal(problem.requestId, REQUEST_ID);
    assert.equal(problem.type, `urn:cmvplatform:problem:${code.toLowerCase().replaceAll("_", "-")}`);
  });
});

void test("normalizeProblem_problemDetailsBody_keepsBackendProblem", async () => {
  const body = {
    type: "urn:cmvplatform:problem:idempotency-key-reused",
    title: "Clave reutilizada",
    status: 409,
    code: "IDEMPOTENCY_KEY_REUSED",
    requestId: "synthetic-request-1",
    errors: [{ field: "invitationId", code: "INVALID_FORMAT", message: "Formato inválido" }],
  };

  const problem = await normalized(gatewayResponse(409, JSON.stringify(body), "application/problem+json"));

  assert.deepEqual(problem, body);
});

void test("normalizeProblem_malformedProblemBody_fallsBackToGatewayCode", async () => {
  const problem = await normalized(gatewayResponse(502, "{", "application/problem+json"));

  assert.equal(problem.code, "GATEWAY_UNAVAILABLE");
});
