export const GatewayProblemCode = {
  UNAUTHORIZED: "GATEWAY_UNAUTHORIZED",
  ROUTE_NOT_FOUND: "GATEWAY_ROUTE_NOT_FOUND",
  PAYLOAD_TOO_LARGE: "GATEWAY_PAYLOAD_TOO_LARGE",
  THROTTLED: "GATEWAY_THROTTLED",
  UNAVAILABLE: "GATEWAY_UNAVAILABLE",
} as const;

export type GatewayProblemCode = (typeof GatewayProblemCode)[keyof typeof GatewayProblemCode];
