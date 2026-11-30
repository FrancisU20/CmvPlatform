import { useMobileSession } from "../auth/use-mobile-session.ts";
import { SessionPanel } from "./session-panel.tsx";

export function MobileSessionScreen() {
  const { status, actions } = useMobileSession();
  return <SessionPanel status={status} actions={actions} />;
}
