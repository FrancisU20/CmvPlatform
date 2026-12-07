import { Text, View } from "react-native";

import type { passwordRequirements } from "../auth/password-requirements.ts";
import { memberStyles as styles } from "./member-styles.ts";

export function PasswordRequirementList({ requirements }: {
  readonly requirements: ReturnType<typeof passwordRequirements>;
}) {
  return (
    <View style={styles.requirements}>
      {requirements.map(({ id: requirementId, label, met }) => (
        <Text key={requirementId} style={[styles.requirement, met && styles.requirementMet]}
          accessibilityLabel={`${label}. ${met ? "Cumplido" : "Pendiente"}`}>
          {met ? "✓" : "○"} {label}
        </Text>
      ))}
    </View>
  );
}
