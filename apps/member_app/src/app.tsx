import { StatusBar } from "expo-status-bar";
import { useState } from "react";
import { Text } from "react-native";

import { useIdentitySession } from "./auth/use-identity-session.ts";
import { useTenantSelection } from "./enrollment/use-tenant-selection.ts";
import { TENANT_UNAVAILABLE } from "./enrollment/use-enrollment.ts";
import { BrandLayout } from "./screens/brand-layout.tsx";
import { EnrollmentScreen } from "./screens/enrollment-screen.tsx";
import { IdentityScreen } from "./screens/identity-screen.tsx";
import { LogoutScreen } from "./screens/logout-screen.tsx";
import { MemberButton } from "./screens/member-button.tsx";
import { memberStyles as styles } from "./screens/member-styles.ts";

function MemberApp() {
  const identity = useIdentitySession();
  const selected = useTenantSelection();
  const [closing, setClosing] = useState(false);
  if (identity.loading) {
    return <BrandLayout title="Verificando sesión…" />;
  }
  if (identity.session === null) {
    return <IdentityScreen submit={identity.submit} />;
  }
  if (closing) {
    return <LogoutScreen signOut={identity.signOut} cancel={() => { setClosing(false); }} />;
  }
  if (selected === undefined) {
    return <BrandLayout title="Cargando inscripción…" />;
  }
  if (selected === null) {
    return (
      <BrandLayout title="Inscripción">
        <Text accessibilityLiveRegion="polite" style={styles.message}>{TENANT_UNAVAILABLE}</Text>
        <MemberButton secondary title="Cerrar sesión" onPress={() => { setClosing(true); }} />
      </BrandLayout>
    );
  }
  return <EnrollmentScreen key={selected} api={identity.api} tenantId={selected} csrfToken={identity.session.csrfToken}
    onLogout={() => { setClosing(true); }} />;
}

export function App() {
  return <><MemberApp /><StatusBar style="light" /></>;
}
