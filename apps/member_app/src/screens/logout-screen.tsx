import { useState } from "react";
import { Text } from "react-native";

import { BrandLayout } from "./brand-layout.tsx";
import { MemberButton } from "./member-button.tsx";
import { memberStyles as styles } from "./member-styles.ts";

export function LogoutScreen({ signOut, cancel }: {
  readonly signOut: (everywhere: boolean) => Promise<boolean>;
  readonly cancel: () => void;
}) {
  const [working, setWorking] = useState(false);
  const [failed, setFailed] = useState(false);
  const [allDevices, setAllDevices] = useState(false);

  async function close() {
    setWorking(true);
    const success = await signOut(allDevices);
    setFailed(!success);
    setWorking(false);
    if (success) {
      cancel();
    }
  }

  return (
    <BrandLayout title={allDevices ? "¿Cerrar sesión en todos tus dispositivos?" : "¿Quieres cerrar sesión?"}>
      {failed && <Text accessibilityLiveRegion="polite" style={styles.message}>No pudimos cerrar la sesión. Inténtalo de nuevo.</Text>}
      <MemberButton title={allDevices ? "Cerrar todas las sesiones" : "Cerrar sesión"} disabled={working}
        onPress={() => void close()} />
      {!allDevices && <MemberButton secondary title="Cerrar en todos los dispositivos" disabled={working}
        onPress={() => { setAllDevices(true); }} />}
      <MemberButton secondary title="Cancelar" disabled={working} onPress={allDevices ? () => { setAllDevices(false); } : cancel} />
    </BrandLayout>
  );
}
