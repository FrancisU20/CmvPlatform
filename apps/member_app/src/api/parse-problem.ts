import type { FieldError } from "./field-error.ts";
import type { JsonValue } from "./json-value.ts";
import type { ProblemDetails } from "./problem-details.ts";

type JsonObject = { readonly [key: string]: JsonValue };

function asObject(value: JsonValue | undefined): JsonObject | null {
  return typeof value === "object" && value !== null && !Array.isArray(value) ? (value as JsonObject) : null;
}

function asFieldError(value: JsonValue): FieldError | null {
  const candidate = asObject(value);
  const field = candidate?.["field"];
  const code = candidate?.["code"];
  const message = candidate?.["message"];
  return typeof field === "string" && typeof code === "string" && typeof message === "string"
    ? { field, code, message }
    : null;
}

function fieldErrors(value: JsonValue | undefined): readonly FieldError[] | null {
  if (value === undefined) {
    return [];
  }
  if (!Array.isArray(value)) {
    return null;
  }
  const parsed = value.map(asFieldError);
  return parsed.some((error) => error === null) ? null : parsed.filter((error): error is FieldError => error !== null);
}

function readJson(body: string): JsonValue | undefined {
  try {
    return JSON.parse(body) as JsonValue;
  } catch {
    return undefined;
  }
}

export function parseProblem(body: string): ProblemDetails | null {
  const candidate = asObject(readJson(body));
  const type = candidate?.["type"];
  const title = candidate?.["title"];
  const status = candidate?.["status"];
  const code = candidate?.["code"];
  const requestId = candidate?.["requestId"];
  const detail = candidate?.["detail"];
  const errors = fieldErrors(candidate?.["errors"]);
  const valid =
    typeof type === "string" &&
    typeof title === "string" &&
    typeof status === "number" &&
    typeof code === "string" &&
    typeof requestId === "string" &&
    errors !== null;
  if (!valid) {
    return null;
  }
  return {
    type,
    title,
    status,
    code,
    requestId,
    ...(typeof detail === "string" ? { detail } : {}),
    ...(errors.length > 0 ? { errors } : {}),
  };
}
