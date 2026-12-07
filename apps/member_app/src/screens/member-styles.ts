import { StyleSheet } from "react-native";

const BRAND_SIZE = 152;

export const memberStyles = StyleSheet.create({
  page: { flexGrow: 1, alignItems: "center", backgroundColor: "#FFFFFF", paddingHorizontal: 24, paddingVertical: 32 },
  content: { width: "100%", maxWidth: 430, gap: 14 },
  brand: { width: BRAND_SIZE, height: BRAND_SIZE, alignSelf: "center", marginBottom: 8 },
  title: { color: "#152333", fontSize: 26, fontWeight: "700" },
  label: { color: "#203449", fontSize: 15, fontWeight: "600" },
  text: { color: "#344861", fontSize: 16, lineHeight: 23 },
  message: { color: "#66450A", fontSize: 15, lineHeight: 22 },
  field: { gap: 5 },
  requirements: { gap: 3, marginTop: 4 },
  requirement: { color: "#A32622", fontSize: 14, lineHeight: 20 },
  requirementMet: { color: "#176640" },
  input: {
    minHeight: 47, backgroundColor: "#F7FAFD", color: "#152333", borderColor: "#8091A5",
    borderWidth: 1, borderRadius: 9, paddingHorizontal: 13, paddingVertical: 10, fontSize: 16,
  },
  button: { minHeight: 46, justifyContent: "center", alignItems: "center", borderRadius: 8, padding: 10 },
  primary: { backgroundColor: "#F3CC70" },
  buttonText: { fontSize: 16, fontWeight: "700", textAlign: "center", color: "#172230" },
  linkText: { fontSize: 15, fontWeight: "600", textAlign: "center", color: "#30557A", textDecorationLine: "underline" },
  disabled: { opacity: 0.55 },
  site: { borderWidth: 1, borderColor: "#8091A5", borderRadius: 8, padding: 12, minHeight: 46 },
  siteSelected: { borderColor: "#A47118", backgroundColor: "#FFF3D5" },
});
