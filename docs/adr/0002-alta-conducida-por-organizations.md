# ADR 0002: Alta en un tenant conducida por Organizations

## Estado
Aceptada

## Contexto
Una cuenta sin persona ni membresía tiene que poder inscribirse en una iglesia. El diseño inicial exponía `RegisterInTenant` de People al BFF como única operación de solo cuenta, pero People no puede validar que el tenant exista y esté activo, y Organizations no publicaba ninguna consulta de tenant. Validar desde el BFF antes de llamar a People deja una ventana entre la consulta y la escritura y pone una regla de negocio en el BFF.

## Decisión
- Organizations, dueño del tenant y de la membresía, inicia y conduce el alta. Valida tenant y sede en la misma transacción que guarda el alta, y vuelve a validarlos al crear la membresía.
- People solo se invoca por IAM desde el gestor de proceso de Organizations (`RegisterInTenant`, `ConfirmPersonRegistration`); el BFF solo puede llamar a `ResolvePersonForAccount`. Cada módulo publica una función por llamador con su lista de operaciones permitidas.
- El ciclo de vida del tenant (`Active`, `Suspended`, `Closed`) es independiente de su política de inscripción (`Open`, `Closed`, ampliable a `InviteOnly`).
- El catálogo de solo cuenta del BFF tiene exactamente `GetEnrollmentOptions`, `StartEnrollment` y `GetMyEnrollment`.
- Los datos personales de un proceso son transitorios: viven en el registro del proceso y se borran al cerrarlo; la cola solo transporta la referencia.
- La persona creada por un alta es provisional durante 30 días hasta que Organizations la confirma.

## Consecuencias
- Un tenant inválido se rechaza antes de crear datos en People, sin ventana de carrera.
- El alta es asíncrona: la app consulta su estado.
- `ProvisionMembership` v1 queda sin llamador y se conserva como contrato obsoleto.
- Si un tenant se suspende a mitad del alta, la persona provisional queda inerte y se borra a los 30 días.
- Un alta abierta vence a los 30 días: Organizations la trata como inexistente desde ese momento, aunque DynamoDB la borre días después. Si venció con la membresía ya creada, esa membresía queda `Pending` sin permisos, y la siguiente alta de la misma cuenta la reemplaza.
- Riesgo residual: el stream de la tabla (`NEW_IMAGE`) copia el nombre y el apellido del alta durante 24 horas. El filtro del relay descarta esos registros y nadie más lee el stream.
- Riesgo residual: un módulo comprometido podría falsificar el sobre de invocación (ver architecture.md).
