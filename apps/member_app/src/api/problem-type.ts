const PROBLEM_TYPE_PREFIX = "urn:cmvplatform:problem:";

export function problemType(code: string): string {
  return `${PROBLEM_TYPE_PREFIX}${code.toLowerCase().replaceAll("_", "-")}`;
}
