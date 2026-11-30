import type { ProblemDetails } from "./problem-details.ts";

export type ApiResult<T> = { readonly ok: true; readonly value: T } | { readonly ok: false; readonly problem: ProblemDetails };
