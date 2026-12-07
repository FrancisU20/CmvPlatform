export function membershipLabel(status: string): string {
  switch (status) {
    case "Active":
      return "Activa";
    case "PendingGuardianConsent":
      return "Pendiente de autorización del representante";
    case "Withdrawn":
      return "Retirada";
    default:
      return "Pendiente de activación";
  }
}
