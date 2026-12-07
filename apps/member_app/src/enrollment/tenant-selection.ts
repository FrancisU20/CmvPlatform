const UUID = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
const TENANT_PARAMETER = "tenant";

export function tenantSelection(url: string | null, fallback: string): string | null {
  try {
    const parameters = new URL(url ?? "cmvplatform://enroll").searchParams.getAll(TENANT_PARAMETER);
    const selected = parameters.length === 0 ? fallback : parameters.length === 1 ? parameters[0] : undefined;
    return typeof selected === "string" && UUID.test(selected) ? selected : null;
  } catch {
    return null;
  }
}
