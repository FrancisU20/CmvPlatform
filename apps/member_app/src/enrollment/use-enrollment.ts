import * as Crypto from "expo-crypto";
import { useCallback, useEffect, useRef, useState } from "react";

import type { ApiClient } from "../api/api-client.ts";
import type { JsonValue } from "../api/json-value.ts";
import { isWeb } from "../auth/member-api.ts";
import type { EnrollmentOptions } from "./enrollment-options.ts";
import type { EnrollmentStatus } from "./enrollment-status.ts";
import { enrollmentPhase, enrollmentRejection, readMembership, readOptions } from "./read-enrollment.ts";

const STATUS_INTERVAL_MS = 2500;
const SYSTEM_FAILURE = "No se pudo consultar la inscripción. Vuelve a intentarlo.";
export const TENANT_UNAVAILABLE = "No pudimos abrir la inscripción de esta iglesia.";

export function useEnrollment(api: ApiClient, tenantId: string, csrfToken?: string) {
  const [options, setOptions] = useState<EnrollmentOptions | null>(null);
  const [status, setStatus] = useState<EnrollmentStatus>({ kind: "ready" });
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const attempt = useRef<{ readonly fingerprint: string; readonly key: string } | null>(null);
  const path = `${isWeb ? "/web" : "/m"}/tenants/${tenantId}`;

  const updateStatus = useCallback(async (value: JsonValue, active: () => boolean) => {
    switch (enrollmentPhase(value)) {
      case "InProgress":
        setStatus({ kind: "pending" });
        return;
      case "Rejected":
        attempt.current = null;
        setStatus(enrollmentRejection(value));
        return;
      case "Completed": {
        const member = await api.get(`${path}/membership`);
        if (active()) {
          const view = member.ok ? readMembership(member.value) : null;
          if (view === null) {
            setMessage(SYSTEM_FAILURE);
          } else {
            setStatus(view);
          }
        }
        return;
      }
      default:
        setMessage(SYSTEM_FAILURE);
    }
  }, [api, path]);

  const refresh = useCallback(async (active: () => boolean) => {
    const current = await api.get(`${path}/enrollments/me`);
    if (!active()) {
      return;
    }
    if (current.ok) {
      await updateStatus(current.value, active);
      return;
    }
    if (current.problem.code === "ENROLLMENT_NOT_FOUND") {
      setStatus({ kind: "ready" });
      return;
    }
    setMessage(current.problem.code === "TENANT_NOT_FOUND" ? TENANT_UNAVAILABLE : SYSTEM_FAILURE);
  }, [api, path, updateStatus]);

  const load = useCallback(async (active: () => boolean) => {
    setLoading(true);
    setMessage("");
    try {
      const response = await api.get(`${path}/enrollment-options`);
      if (!active()) {
        return;
      }
      const view = response.ok ? readOptions(response.value) : null;
      setOptions(view);
      if (view === null) {
        setMessage(!response.ok && response.problem.code === "TENANT_NOT_FOUND" ? TENANT_UNAVAILABLE : SYSTEM_FAILURE);
        return;
      }
      await refresh(active);
    } catch {
      if (active()) {
        setMessage(SYSTEM_FAILURE);
      }
    } finally {
      if (active()) {
        setLoading(false);
      }
    }
  }, [api, path, refresh]);

  useEffect(() => {
    let active = true;
    void load(() => active);
    return () => { active = false; };
  }, [load]);

  useEffect(() => {
    if (status.kind !== "pending" || message !== "") {
      return;
    }
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const schedule = () => {
      timer = setTimeout(() => {
        void refresh(() => active).then(() => { if (active) schedule(); }).catch(() => {
          if (active) setMessage(SYSTEM_FAILURE);
        });
      }, STATUS_INTERVAL_MS);
    };
    schedule();
    return () => { active = false; clearTimeout(timer); };
  }, [message, refresh, status.kind]);

  async function start(givenName: string, familyName: string, primarySiteId: string) {
    const body = { givenName: givenName.trim(), familyName: familyName.trim(), primarySiteId };
    const fingerprint = JSON.stringify(body);
    if (attempt.current?.fingerprint !== fingerprint) {
      attempt.current = { fingerprint, key: Crypto.randomUUID() };
    }
    setMessage("");
    setSubmitting(true);
    try {
      const response = await api.send("POST", `${path}/enrollments`, body, {
        idempotent: true, idempotencyKey: attempt.current.key, ...(csrfToken === undefined ? {} : { csrfToken }),
      });
      if (response.ok) {
        await updateStatus(response.value, () => true);
      } else {
        setMessage(response.problem.code === "TENANT_NOT_FOUND" ? TENANT_UNAVAILABLE : SYSTEM_FAILURE);
      }
    } catch {
      setMessage(SYSTEM_FAILURE);
    } finally {
      setSubmitting(false);
    }
  }

  return { options, status, message, loading, submitting, start, retry: () => load(() => true) };
}
