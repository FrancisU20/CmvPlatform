# Estándar HTTP

El contrato fuente es `backend/app_bff/contracts/openapi.yaml` en OpenAPI 3.1.

## Formato

- JSON en `camelCase`, fechas `YYYY-MM-DD` y timestamps UTC ISO 8601 con `Z`.
- El BFF valida body, path, query y headers en el límite HTTP.
- El recurso se devuelve directamente. Las listas paginadas usan `{ "items": [...], "nextCursor": "..." }`.
- Los flujos de identidad propios consumen JSON y devuelven Problem Details.

## Idempotencia

- `Idempotency-Key` (UUID) es obligatorio en todo comando con efectos.
- El ámbito es cuenta + tenant + operación + clave.
- La huella es SHA-256 del método, la plantilla de ruta, **los parámetros de ruta que identifican el recurso** y el body canónico. Reutilizar una clave para aceptar otra invitación devuelve 409 aunque el body sea igual.
- La calcula el BFF y viaja en `idempotency.fingerprint` del sobre `module-invocation.v1`. No incluye cuenta ni tenant, que forman parte de la clave del registro.
- Forma canónica: JSON del body ya validado, con claves ordenadas, sin espacios y en UTF-8 sin escapar; los parámetros de ruta se ordenan por nombre; no entran headers. Un número no entero en el body se rechaza con 400.
- Las invocaciones internas de los procesos entre módulos usan `idempotency: null` y su `processReference`.
- Exentos: `/auth/logout`, `/web/session/revoke-all` y `/m/session/revoke-all` pertenecen al plano de identidad y son idempotentes por naturaleza; no exigen `Idempotency-Key`.

| Caso | Respuesta |
|---|---|
| Misma clave y misma huella | Se repite la respuesta guardada |
| Misma clave y otra huella | 409 `IDEMPOTENCY_KEY_REUSED` |
| Misma clave todavía en curso | 409 `IDEMPOTENCY_IN_PROGRESS` |
| Falta la clave | 400 `IDEMPOTENCY_KEY_REQUIRED` |
| La clave no es un UUID | 400 `IDEMPOTENCY_KEY_INVALID` |

El resultado idempotente se guarda en el Unit of Work del módulo y expira a las 24 horas.

## Códigos

| Código | Uso |
|---|---|
| 200 | Resultado |
| 201 | Creación |
| 202 | Trabajo pendiente |
| 204 | Sin cuerpo |
| 400 | JSON malformado, esquema inválido o encabezado obligatorio ausente |
| 401 | Sin sesión, sesión vencida o revocada, o token inválido |
| 403 | Autenticado sin permiso sobre un recurso que ya puede conocer |
| 404 | No existe o confirmar su existencia revelaría datos de otro hogar, sede o tenant |
| 409 | Conflicto de estado o de idempotencia |
| 422 | Payload válido rechazado por una regla de negocio |
| 429 | Límite de intentos, con `Retry-After` |
| 500 | Error inesperado con detalle genérico |
| 503 | Dependencia no disponible, con `Retry-After` |

Un comando que deja trabajo asíncrono responde 202; el alta en un tenant responde 202 la primera vez y 200 con el estado si la cuenta ya tiene un alta en curso o completada.

Las operaciones de alta (`enrollment-options`, `enrollments` y `enrollments/me`) admiten 20 intentos por cuenta y minuto; después responden 429 `TOO_MANY_ATTEMPTS` con `Retry-After`.

Invitar por cédula responde siempre 201 con la invitación `Pending`, exista o no la persona, y con límite de intentos.

## Sesión web y token móvil

- La cookie `__Host-cmv_session` es opaca (256 bits), con `Secure`, `HttpOnly`, `SameSite=Lax`, `Path=/` y sin `Domain`. La tabla guarda solo su SHA-256.
- Los tokens de Cognito se guardan cifrados con AES-GCM en la tabla del BFF y nunca salen del servidor.
- Las peticiones web que modifican datos exigen `Origin` igual al de la app y `X-CSRF-Token`, que entrega `GET /web/session`.
- Antes de enviar credenciales, la app web solicita `GET /web/auth/bootstrap`. El BFF autentica el origen CloudFront, emite un token CSRF y una cookie temporal `__Host-cmv_identity`. Las mutaciones `POST /web/auth/*` requieren ambos y un `Origin` exacto.
- En móvil, la app llama a las rutas específicas `POST /m/auth/*`. `/m/auth/login` y `/m/auth/refresh` devuelven un JWT de acceso con alcance `cmv-api/mobile` y una credencial opaca de renovación. Ambos se guardan en SecureStore. Las demás rutas móviles requieren el JWT.
- Registro, reenvío y solicitud de recuperación devuelven 204 con resultado neutro. El BFF aplica contadores HMAC por correo canónico y dirección de origen antes de llamar a Cognito. Las credenciales, códigos y tokens quedan fuera de logs, trazas y errores. La confirmación automática se limita al dominio sintético en DEV.
- Registro y restablecimiento requieren entre 12 y 256 caracteres Unicode, al menos una mayúscula A–Z y un dígito 0–9. Se admiten espacios entre caracteres. El BFF devuelve `400 REQUEST_INVALID` al recibir una contraseña nueva fuera de esa política. El registro requiere que la persona confirme los 13 años con `ageConfirmed: true`.
- `POST /web/session/logout` expira la cookie web. `POST /m/auth/logout` revoca la familia de la sesión móvil. Los endpoints de E1 `/auth/login`, `/auth/callback` y `/auth/logout` se retiran en DEV y el usuario vuelve a iniciar sesión.
- Cerrar sesión en todos los dispositivos guarda `revokedBefore` por cuenta. El BFF rechaza con 401 la sesión web creada antes y el token móvil emitido antes, aunque el autorizador todavía lo acepte. El BFF usa el instante de autenticación original para que renovar un token no reactive la sesión.

## Errores

- Formato RFC 9457 con `application/problem+json`: `type` (`urn:cmvplatform:problem:<código en kebab-case>`, por ejemplo `urn:cmvplatform:problem:idempotency-key-reused` para `IDEMPOTENCY_KEY_REUSED`), `title`, `status`, `code`, `requestId` y `detail` opcional; un 500 nunca expone el detalle interno. La validación por campo agrega `errors` con `field`, `code` y `message`.
- La app decide solo con `code`.
- Cada módulo define sus errores de negocio en Python y los devuelve en `module-result.v1` con `code` y `kind`; el BFF conserva el `code` y traduce el `kind` a estado HTTP. Un módulo caído o un error inesperado del módulo responde 503 `MODULE_UNAVAILABLE` con `Retry-After: 1`.
- Las rutas `/web/admin/*` y `/m/admin/*` responden 403 `PRIVILEGED_OPERATIONS_DISABLED` a cualquier sesión normal.
- API Gateway HTTP genera respuestas `{"message": ...}` que no se pueden personalizar. El cliente de React Native las normaliza por estado: 401 y 403 a `GATEWAY_UNAUTHORIZED`, 404 a `GATEWAY_ROUTE_NOT_FOUND`, 413 a `GATEWAY_PAYLOAD_TOO_LARGE`, 429 a `GATEWAY_THROTTLED` y cualquier otro a `GATEWAY_UNAVAILABLE`, y toma el `requestId` de `apigw-requestid`.
- Con dominio propio, el endpoint `execute-api` queda deshabilitado; la web llega al HTTP API por CloudFront y el dominio de la API como origen, y la app móvil por ese mismo dominio.

## Contratos internos y CI

- Comandos, consultas, eventos y `email-request` son esquemas JSON versionados. Un `*.vN.schema.json` es inmutable una vez publicado en `master`; un cambio exige una versión nueva.
- La CI ejecuta `oasdiff breaking` contra la rama destino y valida los ejemplos sintéticos de cada esquema.
