const MINIMUM_LENGTH = 12;
const MAXIMUM_LENGTH = 256;
const UPPERCASE_PATTERN = /[A-Z]/;
const DIGIT_PATTERN = /[0-9]/;
const SPACE = " ";

export function passwordRequirements(password: string) {
  const length = Array.from(password).length;
  return [
    {
      id: "length",
      label: `Entre ${String(MINIMUM_LENGTH)} y ${String(MAXIMUM_LENGTH)} caracteres`,
      met: length >= MINIMUM_LENGTH && length <= MAXIMUM_LENGTH,
    },
    { id: "uppercase", label: "Mínimo una mayúscula (A–Z)", met: UPPERCASE_PATTERN.test(password) },
    { id: "digit", label: "Mínimo un número (0–9)", met: DIGIT_PATTERN.test(password) },
    {
      id: "edge-space",
      label: "Sin espacios al inicio ni al final",
      met: length > 0 && !password.startsWith(SPACE) && !password.endsWith(SPACE),
    },
  ];
}
