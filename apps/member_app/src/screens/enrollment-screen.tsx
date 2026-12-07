import { useState } from "react";
import { Pressable, Text } from "react-native";

import type { ApiClient } from "../api/api-client.ts";
import { membershipLabel } from "../enrollment/membership-label.ts";
import { TENANT_UNAVAILABLE, useEnrollment } from "../enrollment/use-enrollment.ts";
import { BrandLayout } from "./brand-layout.tsx";
import { MemberButton } from "./member-button.tsx";
import { MemberField } from "./member-field.tsx";
import { memberStyles as styles } from "./member-styles.ts";

const NAME_LENGTH = 80;

export function EnrollmentScreen({ api, tenantId, csrfToken, onLogout }: {
  readonly api: ApiClient;
  readonly tenantId: string;
  readonly csrfToken: string | undefined;
  readonly onLogout: () => void;
}) {
  const [givenName, setGivenName] = useState("");
  const [familyName, setFamilyName] = useState("");
  const [selectedSite, setSelectedSite] = useState("");
  const flow = useEnrollment(api, tenantId, csrfToken);
  const status = flow.status;
  const site = flow.options?.sites.find((candidate) => status.kind === "member" && candidate.siteId === status.siteId);
  const canEnroll = (status.kind === "ready" || status.kind === "rejected") && flow.options !== null && !flow.loading &&
    flow.message !== TENANT_UNAVAILABLE;
  const showRetry = flow.message !== "" && flow.message !== TENANT_UNAVAILABLE;
  const canSubmit = givenName.trim() !== "" && familyName.trim() !== "" && selectedSite !== "";
  const title = status.kind === "member" ? "Tu membresía" : "Inscríbete en tu iglesia";

  return (
    <BrandLayout title={title}>
      {flow.options !== null && <Text style={styles.text}>{flow.options.displayName}</Text>}
      {flow.loading && <Text accessibilityLiveRegion="polite" style={styles.text}>Cargando inscripción…</Text>}
      {flow.message !== "" && <Text accessibilityLiveRegion="polite" style={styles.message}>{flow.message}</Text>}
      {status.kind === "pending" && (
        <Text accessibilityLiveRegion="polite" style={styles.text}>Tu inscripción está en curso.</Text>
      )}
      {status.kind === "rejected" && <Text accessibilityLiveRegion="polite" style={styles.message}>{status.reason}</Text>}
      {status.kind === "member" && <>
        <Text accessibilityLiveRegion="polite" style={styles.label}>{membershipLabel(status.status)}</Text>
        {site !== undefined && <Text style={styles.text}>Sede principal · {site.displayName}</Text>}
      </>}
      {canEnroll && <>
        <MemberField label="Nombre" value={givenName} onChangeText={setGivenName}
          autoCapitalize="words" editable={!flow.submitting} maxLength={NAME_LENGTH} />
        <MemberField label="Apellido" value={familyName} onChangeText={setFamilyName}
          autoCapitalize="words" editable={!flow.submitting} maxLength={NAME_LENGTH} />
        <Text style={styles.label}>Sede</Text>
        {flow.options?.sites.map((entry) => (
          <Pressable key={entry.siteId} accessibilityRole="radio" disabled={flow.submitting}
            accessibilityState={{ checked: selectedSite === entry.siteId, disabled: flow.submitting }}
            style={[styles.site, selectedSite === entry.siteId && styles.siteSelected]}
            onPress={() => { setSelectedSite(entry.siteId); }}>
            <Text style={styles.text}>{entry.displayName}</Text>
          </Pressable>
        ))}
        <MemberButton title="Enviar inscripción" disabled={!canSubmit || flow.submitting}
          onPress={() => void flow.start(givenName, familyName, selectedSite)} />
      </>}
      {showRetry && <MemberButton secondary title="Volver a consultar" onPress={() => void flow.retry()} />}
      <MemberButton secondary title="Cerrar sesión" onPress={onLogout} />
    </BrandLayout>
  );
}
