# Arquitectura de CmvPlatform

CmvPlatform es un proyecto independiente. DEV tiene su propia cuenta AWS y su propia zona DNS, delegada desde la zona superior: los subdominios `app-dev` y `api-dev` cuelgan del dominio padre que se pasa como contexto de CDK al desplegar, y el repositorio no nombra ese dominio.

## Reglas de módulos

- Cada módulo tiene las capas `domain`, `application`, `adapters` y `entrypoints`. El dominio usa solo la biblioteca estándar. Los casos de uso llaman a puertos y los adaptadores implementan DynamoDB, Cognito, Brevo, OCR y los clientes hacia otros módulos.
- Ningún módulo importa código de otro. Se comunican con contratos JSON versionados en su carpeta `contracts/` (`operations/` para comandos y consultas, `events/` para eventos).
- `backend/observability` y `backend/messaging` se usan solo desde `adapters` y `entrypoints`. `messaging` aporta el sobre de eventos y el relay del outbox; cada módulo es dueño de sus eventos, sus esquemas y sus reglas de publicación.
- Cada módulo es dueño de su tabla DynamoDB (`cmv-{ambiente}-{módulo}`). IAM limita cada Lambda a su propia tabla.
- Los módulos solo se invocan desde el BFF o desde los llamadores autorizados por IAM, por eso aceptan el contexto del sobre `module-invocation.v1`. Riesgo residual: un módulo comprometido podría falsificar ese contexto.
- `import-linter` hace cumplir las capas, la independencia entre módulos y la prohibición de dependencias de infraestructura en `domain` y `application`.
- Los adaptadores simulados viven solo en `adapters/simulated/`. El empaquetado de producción excluye esa carpeta y el simulador nunca concede permisos fuera de DEV.
- Cada módulo declara en `module.toml` qué contratos consume; la CI usa ese archivo para probar el módulo afectado y sus consumidores.

## Matriz de módulos

| Módulo | Responsabilidades | Escribe | Contratos públicos | Unit of Work y efectos posteriores |
|---|---|---|---|---|
| AppBff | Autenticación de miembros en Cognito por API, sesión web cifrada, CSRF, renovación y revocación, validación del token móvil, resolución de contexto, límites de intentos, traducción a Problem Details, composición de vistas. No aplica reglas de negocio | `Session`, contadores de intentos | `openapi.yaml`, `module-invocation.v1` | Una escritura por sesión |
| Organizations | Tenants, sedes, pertenencia de la sede al tenant, membresía de iglesia, sede principal e historial, permisos por alcance | `Tenant`, `Site`, `ChurchMembership`, `SiteHistory`, `Grant` | `GetEnrollmentOptions`, `StartEnrollment`, `GetMyEnrollment`, `ResolveMembershipContext`, `GetMembershipSites`, `ListMembersBySite`, `ChangePrimarySite`, `ActivateMembership`; `ProvisionMembership` v1 obsoleto (Organizations crea su propia membresía); eventos `EnrollmentRequested`, `MembershipActivated`, `PrimarySiteChanged` | Transacción con idempotencia, auditoría y outbox |
| People | Perfil, `PersonId`, vínculo cuenta-persona, fichas de dependientes, `AdultEligibilityPolicy`, consentimiento del representante, eliminación de cuenta | `Person`, `AccountPersonLink`, `PersonDocumentIndex`, `GuardianConsent`, `ProcessReference` | `ResolvePersonForAccount`, `GetEligibility`, `FindPersonByTenantDocumentHash`, `GetProfileSummaries`, `RegisterInTenant` y `ConfirmPersonRegistration` (solo desde Organizations), `RegisterDependent`, `LinkAccountToPerson`, `RecordGuardianConsent`, `RequestAccountDeletion`; eventos `PersonRegisteredInTenant`, `GuardianConsentRecorded`, `AccountDeletionRequested` | Transacción con idempotencia, auditoría y outbox; correo al representante después del commit |
| Households | Hogares, gestores, invitaciones, códigos de vinculación y de reclamo, aprobaciones, conflictos, `SinGestor`; coordina `AddDependent` y el reclamo | `Household`, `Membership`, `ManagerRole`, `Invitation`, `JoinCode`, `ClaimCode`, `ClaimRequest`, `DependentAddition`, `HouseholdConflict` | `GetHousehold`, `ListMyInvitations`, `CreateHousehold`, `InviteByDocument`, `AcceptInvitation`, `ResendInvitationNotification`, `IssueJoinCode`, `RedeemJoinCode`, `IssueClaimCode`, `RedeemClaimCode`, `ApproveRequest`, `AddDependent`; eventos `HouseholdMemberJoined`, `InvitationNotificationRequested`, `DependentPersonRequested`, `DependentClaimApproved` | Transacción con idempotencia, auditoría y outbox; correo y `LinkAccountToPerson` después del commit |
| DocumentVerification | Caras, calidad, OCR, MRZ y fecha extraída; confirmación de titularidad por `HolderVerifier`; vínculo único documento-cuenta; claves HMAC y `H_tenant` | `VerificationCase`, `FaceCapture`, `IdentityAssurance`, `DocumentBinding` | `StartVerification`, `GetVerificationStatus`, `GetIdentityAssurance`, `ComputeTenantDocumentHash`; evento `HolderConfirmed` | Transacción por cara o confirmación; borrado de la imagen y evento después del commit |
| Email | Plantillas, envío por el puerto de Brevo, clasificación del resultado y estado de la notificación | `Notification` | `email-request.v1` por SQS, `GetNotificationStatus` | Escrituras condicionales; el envío ocurre fuera de la transacción |

`email-request.v1` lleva `recipientAccountId` y no el correo: el módulo de correo resuelve el destinatario al enviar, así la cola no transporta correos personales.

## Autoridad sobre la identidad

| Decisión | Responsable |
|---|---|
| Confirmar la titularidad del documento | DocumentVerification, mediante `HolderVerifier`. En producción no hay adaptador y el estado queda pendiente |
| Habilitar permisos de adulto | People, con `AdultEligibilityPolicy`: titularidad confirmada, verificador permitido en el ambiente, mayoría de edad calculada hoy y consentimiento para compartir con el tenant |
| Asumir un rol en el hogar | Households, con la elegibilidad de People y sus propias reglas |
| Vincular una cuenta con una ficha | People ejecuta `LinkAccountToPerson`; Households autoriza con el código de un solo uso y la aprobación del adulto |

## Resolución de contexto en el BFF

1. Autentica la sesión web o el token móvil y obtiene la cuenta.
2. `ResolvePersonForAccount` en People. Sin persona confirmada, 404 neutro `TENANT_NOT_FOUND`, salvo en las rutas de alta: el catálogo de acceso del BFF niega por defecto y solo `GetEnrollmentOptions`, `StartEnrollment` y `GetMyEnrollment` aceptan un contexto de solo cuenta (sin persona, sede ni permisos, `grants: []`), con límite de intentos por cuenta.
3. `ResolveMembershipContext` en Organizations: valida la sede del tenant, el estado de la membresía, la sede activa y los permisos. Sede ajena, 404.
4. Arma el sobre con `requestId`, `traceparent`, la cuenta, el tenant, la persona, la sede, los permisos y la idempotencia. Cada módulo vuelve a autorizar sobre el recurso concreto.

No se guarda el contexto en caché, para que un permiso retirado deje de valer en la siguiente solicitud.

## Aceptar una invitación

1. El BFF resuelve el contexto y exige `Idempotency-Key`.
2. Households revisa la idempotencia: misma clave y misma huella repiten la respuesta; otra huella, 409 `IDEMPOTENCY_KEY_REUSED`; en curso, 409 `IDEMPOTENCY_IN_PROGRESS`.
3. Comprueba que la invitación esté dirigida a la persona autenticada. Si no existe o no es suya, 404.
4. Si ya la aceptó esa persona, devuelve 200 con la membresía existente aunque la clave sea nueva. Revocada o vencida, 409 `INVITATION_NOT_PENDING`.
5. Sin elegibilidad de adulto, 403 `ADULT_VERIFICATION_REQUIRED`.
6. Un solo `TransactWriteItems` guarda la invitación aceptada, la membresía, el rol de gestor, el resultado idempotente, la auditoría y el outbox. La primera aceptación responde 201.
7. Si la transacción se cancela, relee el estado y vuelve al paso 2 o 4.
8. Después del commit, el relay publica la notificación. Un fallo de Brevo no revierte la membresía.

## Procesos entre People y Households

El módulo que inicia guarda un registro de proceso con una referencia estable (UUIDv5 del tenant, la cuenta, la operación y la `Idempotency-Key`) y un estado pendiente recuperable, junto con su evento de outbox. El relay lo envía a `cmv-{ambiente}-households-process`, el gestor del proceso llama a People con un comando idempotente por esa referencia y cierra el proceso con una transacción condicional. Se reanuda por reintento de SQS, por reintento del cliente con la misma clave o por reenvío desde la DLQ.

- `AddDependent`: `PendingPerson` → `RegisterDependent(ref)` → `Completed` con la membresía. Un reintento devuelve el mismo `PersonId` y no crea otra membresía.
- Reclamo de ficha: `ApprovedLinkPending` con el código consumido → `LinkAccountToPerson(ref = claimId)` → `Completed`, `Conflict` o `Rejected`. El reclamo se completa solo cuando People confirma el vínculo y no crea membresías.

## Alta en un tenant

Organizations es dueño del tenant y de la membresía, así que inicia y conduce el alta (ADR 0002).

1. `StartEnrollment` valida en una sola transacción que el tenant esté `Active` con inscripción `Open` y que la sede principal esté activa, y guarda el alta `Pending`, el resultado idempotente, la auditoría y el evento `EnrollmentRequested`. Un tenant que no acepta altas responde el mismo 404 `TENANT_NOT_FOUND` exista o no.
2. El relay lleva el evento por el stream de la tabla a `cmv-{ambiente}-organizations-process`. El mensaje solo lleva la referencia del proceso.
3. El gestor llama a `RegisterInTenant(ref)` en People (`PersonRegistered`), crea la membresía `Pending` volviendo a comprobar tenant y sede (`MembershipCreated`) y confirma la persona con `ConfirmPersonRegistration(ref)` (`Completed`). Si el tenant dejó de aceptar altas, el alta termina `Rejected` con `TENANT_NOT_ACCEPTING`. Si People ya no encuentra la persona al confirmar (`REGISTRATION_NOT_FOUND`), termina `Rejected` con `PERSON_REJECTED` y la membresía pasa a `Withdrawn` en la misma transacción; un alta posterior la reemplaza. Cualquier otro problema de People se reintenta.
4. Nombre y apellido viven solo en el registro del alta y se borran al cerrarlo. La persona nace provisional con TTL de 30 días: si el alta no se completa, desaparece sola; una nueva alta de la misma cuenta la reutiliza.
5. Una cuenta tiene una sola alta abierta por tenant; con otra clave recibe 200 y el estado actual. Solo después de un rechazo puede empezar otra. Un alta abierta vence a los 30 días, así que un proceso perdido no bloquea la cuenta para siempre ni conserva los nombres sin plazo. Si People reutiliza una persona provisional, renueva su nombre y su plazo.

La membresía nace `Pending`: activarla depende de la verificación de identidad (E3) y del consentimiento del representante (E5). Ninguna membresía recibe permisos implícitos; los permisos salen solo de `Grant`.

Las operaciones administrativas quedan cerradas: cualquier ruta `/web/admin/*` o `/m/admin/*` responde 403 `PRIVILEGED_OPERATIONS_DISABLED` a una sesión normal.
