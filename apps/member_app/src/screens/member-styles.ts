import { StyleSheet } from "react-native";

export const memberStyles = StyleSheet.create({
  page: { flexGrow: 1, alignItems: "center", backgroundColor: "#FFFFFF", paddingHorizontal: 24, paddingVertical: 32 },
  content: { width: "100%", maxWidth: 430, gap: 14 },
  brand: { width: 190, height: 128, alignSelf: "center", marginBottom: 8, borderRadius: 16 },
  title: { color: "#152333", fontSize: 26, fontWeight: "700" },
  label: { color: "#203449", fontSize: 15, fontWeight: "600" },
  text: { color: "#344861", fontSize: 16, lineHeight: 23 },
  message: { color: "#66450A", fontSize: 15, lineHeight: 22 },
  field: { gap: 5 },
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
