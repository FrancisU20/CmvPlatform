export const GatewayProblemCode = {
  UNAUTHORIZED: "GATEWAY_UNAUTHORIZED",
  THROTTLED: "GATEWAY_THROTTLED",
  UNAVAILABLE: "GATEWAY_UNAVAILABLE",
} as const;

export type GatewayProblemCode = (typeof GatewayProblemCode)[keyof typeof GatewayProblemCode];
