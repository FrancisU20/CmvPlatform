import { useWebSession } from "../auth/use-web-session.ts";
import { SessionPanel } from "./session-panel.tsx";

export function WebSessionScreen() {
  const { status, actions } = useWebSession();
  return <SessionPanel status={status} actions={actions} />;
}
