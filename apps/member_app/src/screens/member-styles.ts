import { StyleSheet } from "react-native";

export const memberStyles = StyleSheet.create({
  page: { flexGrow: 1, alignItems: "center", backgroundColor: "#101C29", paddingHorizontal: 24, paddingVertical: 32 },
  content: { width: "100%", maxWidth: 430, gap: 14 },
  brand: { width: 190, height: 128, alignSelf: "center", marginBottom: 8 },
  title: { color: "#FBF6E9", fontSize: 26, fontWeight: "700" },
  label: { color: "#FBF6E9", fontSize: 15, fontWeight: "600" },
  text: { color: "#F2E8D2", fontSize: 16, lineHeight: 23 },
  message: { color: "#F6D78D", fontSize: 15, lineHeight: 22 },
  field: { gap: 5 },
  input: {
    minHeight: 47, backgroundColor: "#192837", color: "#FBF6E9", borderColor: "#718095",
    borderWidth: 1, borderRadius: 9, paddingHorizontal: 13, paddingVertical: 10, fontSize: 16,
  },
  button: { minHeight: 46, justifyContent: "center", alignItems: "center", borderRadius: 8, padding: 10 },
  primary: { backgroundColor: "#E3BD68" },
  buttonText: { fontSize: 16, fontWeight: "700", textAlign: "center", color: "#172230" },
  linkText: { fontSize: 15, fontWeight: "600", textAlign: "center", color: "#F6D78D", textDecorationLine: "underline" },
  disabled: { opacity: 0.55 },
  site: { borderWidth: 1, borderColor: "#718095", borderRadius: 8, padding: 12, minHeight: 46 },
  siteSelected: { borderColor: "#E3BD68", backgroundColor: "#26394C" },
});
