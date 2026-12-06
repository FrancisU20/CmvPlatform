import { Button, StyleSheet, Text, View } from "react-native";

import type { SessionActions } from "../auth/session-actions.ts";
import type { SessionStatus } from "../auth/session-status.ts";

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: "center", justifyContent: "center", gap: 12, padding: 16 },
  title: { fontSize: 22, fontWeight: "600" },
});

function statusText(status: SessionStatus): string {
  switch (status.kind) {
    case "loading":
      return "Verificando sesión…";
    case "signedIn":
      return `Sesión activa hasta ${new Date(status.expiresAt).toLocaleString()}`;
    case "signedOut":
      return status.loginFailed === true ? "No se pudo iniciar sesión. Inténtalo de nuevo." : "No has iniciado sesión";
  }
}

export function SessionPanel({ status, actions }: { status: SessionStatus; actions: SessionActions }) {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>CmvPlatform</Text>
      <Text>{statusText(status)}</Text>
      {status.kind === "signedIn" ? (
        <>
          <Button title="Cerrar sesión" onPress={() => void actions.signOut()} />
          <Button title="Cerrar sesión en todos los dispositivos" onPress={() => void actions.signOutEverywhere()} />
        </>
      ) : (
        <Button title="Iniciar sesión" onPress={() => void actions.signIn()} />
      )}
    </View>
  );
}
