import { IdentityAction } from "../auth/identity-action.ts";

export const identityScreenCopy = {
  [IdentityAction.LOGIN]: { title: "Inicia sesión", action: "Iniciar sesión" },
  [IdentityAction.REGISTER]: { title: "Crea tu cuenta", action: "Crear cuenta" },
  [IdentityAction.CONFIRM]: { title: "Verifica tu correo", action: "Confirmar código" },
  [IdentityAction.REQUEST_RECOVERY]: { title: "Recupera tu contraseña", action: "Solicitar código" },
  [IdentityAction.COMPLETE_RECOVERY]: { title: "Crea una nueva contraseña", action: "Guardar contraseña" },
} as const;
