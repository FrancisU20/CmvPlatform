import type { ReactNode } from "react";
import { Image, ScrollView, Text, View } from "react-native";

import brandLogo from "../../assets/brand/casa-mas-vida.png";
import { memberStyles as styles } from "./member-styles.ts";

export function BrandLayout({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <ScrollView contentContainerStyle={styles.page} keyboardShouldPersistTaps="handled">
      <View style={styles.content}>
        <Image accessible accessibilityLabel="Casa Más Vida · Iglesia Cristiana"
          source={brandLogo} resizeMode="contain" style={styles.brand} />
        <Text accessibilityRole="header" style={styles.title}>{title}</Text>
        {children}
      </View>
    </ScrollView>
  );
}
