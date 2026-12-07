import { useState } from "react";
import { Text } from "react-native";

import type { JsonValue } from "../api/json-value.ts";
import { IdentityAction } from "../auth/identity-action.ts";
import { identityErrorMessage } from "../auth/login-error.ts";
import { passwordRequirements } from "../auth/password-requirements.ts";
import { BrandLayout } from "./brand-layout.tsx";
import { identityScreenCopy } from "./identity-screen-copy.ts";
import { MemberButton } from "./member-button.tsx";
import { MemberField } from "./member-field.tsx";
import { memberStyles as styles } from "./member-styles.ts";
import { PasswordRequirementList } from "./password-requirement-list.tsx";

const DELIVERY_NOTICE = "Si corresponde, recibirás un código en el correo que ingresaste.";
const CODE_LENGTH = 6;
const MINIMUM_REGISTRATION_AGE = 13;
type ScreenAction = keyof typeof identityScreenCopy;

export function IdentityScreen({ submit }: { readonly submit: (action: IdentityAction, body: JsonValue) => Promise<string | null> }) {
  const [screen, setScreen] = useState<ScreenAction>(IdentityAction.LOGIN);
  const [email, setEmail] = useState("");
  const [credential, setCredential] = useState("");
  const [code, setCode] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [confirmingAge, setConfirmingAge] = useState(false);
  const copying = identityScreenCopy[screen];
  const isNewCredential = screen === IdentityAction.REGISTER || screen === IdentityAction.COMPLETE_RECOVERY;
  const asksPassword = isNewCredential || screen === IdentityAction.LOGIN;
  const asksCode = screen === IdentityAction.CONFIRM || screen === IdentityAction.COMPLETE_RECOVERY;
  const requirements = isNewCredential ? passwordRequirements(credential) : [];
  const invalid = email.trim() === "" || (asksPassword && credential === "") ||
    requirements.some(({ met }) => !met) || (asksCode && code.length !== CODE_LENGTH);

  function navigate(action: ScreenAction) {
    setCredential("");
    setCode("");
    setMessage("");
    setConfirmingAge(false);
    setScreen(action);
  }

  async function send(action: IdentityAction) {
    if (sending || (action === IdentityAction.REGISTER && !confirmingAge)) {
      return;
    }
    setSending(true);
    setMessage("");
    const fields = action === IdentityAction.RESEND ? { email } : {
      email,
      ...(action === IdentityAction.REGISTER ? { ageConfirmed: true } : {}),
      ...(asksPassword ? { password: credential } : {}),
      ...(asksCode ? { code } : {}),
    };
    const error = await submit(action, fields);
    setSending(false);
    setConfirmingAge(false);
    if (error !== null) {
      setMessage(identityErrorMessage(error));
      return;
    }
    if (action === IdentityAction.REGISTER || action === IdentityAction.REQUEST_RECOVERY) {
      navigate(action === IdentityAction.REGISTER ? IdentityAction.CONFIRM : IdentityAction.COMPLETE_RECOVERY);
      setMessage(DELIVERY_NOTICE);
    }
    if (action === IdentityAction.RESEND) {
      setMessage(DELIVERY_NOTICE);
    }
    if (action === IdentityAction.CONFIRM || action === IdentityAction.COMPLETE_RECOVERY) {
      navigate(IdentityAction.LOGIN);
      setMessage(action === IdentityAction.CONFIRM ? "Ya puedes iniciar sesión." : "Contraseña actualizada. Inicia sesión.");
    }
  }

  if (confirmingAge) {
    return (
      <BrandLayout title={`¿Tienes ${String(MINIMUM_REGISTRATION_AGE)} años o más?`}>
        <MemberButton title="Sí, crear mi cuenta" disabled={sending} onPress={() => void send(IdentityAction.REGISTER)} />
        <MemberButton secondary title="Volver al registro" disabled={sending} onPress={() => { setConfirmingAge(false); }} />
      </BrandLayout>
    );
  }

  return (
    <BrandLayout title={copying.title}>
      <MemberField label="Correo electrónico" value={email} onChangeText={setEmail} editable={!sending}
        autoCapitalize="none" autoComplete="email" keyboardType="email-address" maxLength={254} />
      {asksCode && <MemberField label="Código" value={code} onChangeText={setCode} editable={!sending}
        autoComplete="one-time-code" keyboardType="number-pad" maxLength={CODE_LENGTH} />}
      {asksPassword && <MemberField label={screen === IdentityAction.COMPLETE_RECOVERY ? "Nueva contraseña" : "Contraseña"}
        value={credential} onChangeText={setCredential} editable={!sending} autoCapitalize="none" secureTextEntry
        autoComplete={isNewCredential ? "new-password" : "current-password"}
        details={isNewCredential && <PasswordRequirementList requirements={requirements} />} />}
      {message !== "" && <Text accessibilityLiveRegion="polite" style={styles.message}>{message}</Text>}
      <MemberButton title={copying.action} disabled={sending || invalid}
        onPress={screen === IdentityAction.REGISTER ? () => { setConfirmingAge(true); } : () => void send(screen)} />
      {screen === IdentityAction.LOGIN ? <>
        <MemberButton secondary title="Olvidé mi contraseña" disabled={sending} onPress={() => { navigate(IdentityAction.REQUEST_RECOVERY); }} />
        <MemberButton secondary title="Crear cuenta" disabled={sending} onPress={() => { navigate(IdentityAction.REGISTER); }} />
      </> : <>
        {screen === IdentityAction.CONFIRM && <MemberButton secondary title="Reenviar código" disabled={sending}
          onPress={() => void send(IdentityAction.RESEND)} />}
        {screen === IdentityAction.COMPLETE_RECOVERY && <MemberButton secondary title="Volver a solicitar código"
          disabled={sending} onPress={() => { navigate(IdentityAction.REQUEST_RECOVERY); }} />}
        <MemberButton secondary title="Ir a iniciar sesión" disabled={sending} onPress={() => { navigate(IdentityAction.LOGIN); }} />
      </>}
    </BrandLayout>
  );
}
