import type { ReactNode } from "react";
import { Text, TextInput, type TextInputProps, View } from "react-native";

import { memberStyles as styles } from "./member-styles.ts";

export function MemberField({ label, details, ...properties }: TextInputProps & {
  readonly label: string;
  readonly details?: ReactNode;
}) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput {...properties} accessibilityLabel={label} autoCorrect={false}
        placeholderTextColor="#596C82" style={styles.input} />
      {details}
    </View>
  );
}
