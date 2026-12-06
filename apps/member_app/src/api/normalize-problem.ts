import { GatewayProblemCode } from "./gateway-problem-code.ts";
import { HttpHeader } from "./http-header.ts";
import { parseProblem } from "./parse-problem.ts";
import type { ProblemDetails } from "./problem-details.ts";
import { problemType } from "./problem-type.ts";
import type { RawResponse } from "./raw-response.ts";

const PROBLEM_MEDIA_TYPE = "application/problem+json";
const UNKNOWN_REQUEST_ID = "unknown";
const GATEWAY_CODES_BY_STATUS: ReadonlyMap<number, GatewayProblemCode> = new Map([
  [401, GatewayProblemCode.UNAUTHORIZED],
  [403, GatewayProblemCode.UNAUTHORIZED],
  [404, GatewayProblemCode.ROUTE_NOT_FOUND],
  [413, GatewayProblemCode.PAYLOAD_TOO_LARGE],
  [429, GatewayProblemCode.THROTTLED],
]);

const GATEWAY_TITLES: Readonly<Record<GatewayProblemCode, string>> = {
  [GatewayProblemCode.UNAUTHORIZED]: "Sesión no válida",
  [GatewayProblemCode.ROUTE_NOT_FOUND]: "Recurso no encontrado",
  [GatewayProblemCode.PAYLOAD_TOO_LARGE]: "Solicitud demasiado grande",
  [GatewayProblemCode.THROTTLED]: "Demasiadas solicitudes",
  [GatewayProblemCode.UNAVAILABLE]: "Servicio no disponible",
};

function gatewayCode(status: number): GatewayProblemCode {
  return GATEWAY_CODES_BY_STATUS.get(status) ?? GatewayProblemCode.UNAVAILABLE;
}

function isProblemResponse(response: RawResponse): boolean {
  return (response.headers.get(HttpHeader.CONTENT_TYPE) ?? "").startsWith(PROBLEM_MEDIA_TYPE);
}

export function normalizeProblem(response: RawResponse): ProblemDetails {
  const problem = isProblemResponse(response) ? parseProblem(response.body) : null;
  if (problem !== null) {
    return problem;
  }
  const code = gatewayCode(response.status);
  return {
    type: problemType(code),
    title: GATEWAY_TITLES[code],
    status: response.status,
    code,
    requestId: response.headers.get(HttpHeader.GATEWAY_REQUEST_ID) ?? UNKNOWN_REQUEST_ID,
  };
}
