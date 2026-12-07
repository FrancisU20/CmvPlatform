export function identityErrorMessage(code: string): string {
  switch (code) {
    case "LOGIN_REJECTED":
    case "TOKEN_REJECTED":
      return "No se pudo completar la solicitud. Revisa los datos e inténtalo de nuevo.";
    case "TOO_MANY_ATTEMPTS":
      return "Hay demasiados intentos. Espera y vuelve a intentarlo.";
    case "REQUEST_INVALID":
      return "Revisa que los datos estén completos y tengan el formato indicado.";
    default:
      return "El servicio no está disponible en este momento. Inténtalo de nuevo.";
  }
}
