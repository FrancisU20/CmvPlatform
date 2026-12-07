import { Pressable, Text } from "react-native";

import { memberStyles as styles } from "./member-styles.ts";

export interface MemberButtonProps {
  readonly title: string;
  readonly onPress: () => void;
  readonly secondary?: boolean;
  readonly disabled?: boolean;
}

export function MemberButton({ title, onPress, secondary = false, disabled = false }: MemberButtonProps) {
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ disabled }} disabled={disabled} onPress={onPress}
      style={[styles.button, !secondary && styles.primary, disabled && styles.disabled]}>
      <Text style={secondary ? styles.linkText : styles.buttonText}>{title}</Text>
    </Pressable>
  );
}
