import { StatusBar } from "expo-status-bar";
import { Platform } from "react-native";

import { MobileSessionScreen } from "./screens/mobile-session-screen.tsx";
import { WebSessionScreen } from "./screens/web-session-screen.tsx";

export function App() {
  return (
    <>
      {Platform.OS === "web" ? <WebSessionScreen /> : <MobileSessionScreen />}
      <StatusBar style="auto" />
    </>
  );
}
