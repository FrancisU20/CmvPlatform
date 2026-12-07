import { Text, TextInput, type TextInputProps, View } from "react-native";

import { memberStyles as styles } from "./member-styles.ts";

export function MemberField({ label, ...properties }: TextInputProps & { readonly label: string }) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput {...properties} accessibilityLabel={label} autoCorrect={false}
        placeholderTextColor="#AEBAC9" style={styles.input} />
    </View>
  );
}
