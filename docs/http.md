# Estándar HTTP

El contrato fuente es `backend/app_bff/contracts/openapi.yaml` en OpenAPI 3.1.

## Formato

- JSON en `camelCase`, fechas `YYYY-MM-DD` y timestamps UTC ISO 8601 con `Z`.
- El BFF valida body, path, query y headers en el límite HTTP.
- El recurso se devuelve directamente. Las listas paginadas usan `{ "items": [...], "nextCursor": "..." }`.
- Los redirects del flujo OAuth se conservan como 302.

## Idempotencia

- `Idempotency-Key` (UUID) es obligatorio en todo comando con efectos.
- El ámbito es cuenta + tenant + operación + clave.
- La huella es SHA-256 del método, la ruta, **los parámetros de ruta que identifican el recurso** y el body canónico. Reutilizar una clave para aceptar otra invitación devuelve 409 aunque el body sea igual.

| Caso | Respuesta |
|---|---|
| Misma clave y misma huella | Se repite la respuesta guardada |
| Misma clave y otra huella | 409 `IDEMPOTENCY_KEY_REUSED` |
| Misma clave todavía en curso | 409 `IDEMPOTENCY_IN_PROGRESS` |
| Falta la clave | 400 `IDEMPOTENCY_KEY_REQUIRED` |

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

Invitar por cédula responde siempre 201 con la invitación `Pending`, exista o no la persona, y con límite de intentos.

## Errores

- Formato RFC 9457 con `application/problem+json`: `type` (`urn:cmvplatform:problem:<código en kebab-case>`, por ejemplo `urn:cmvplatform:problem:idempotency-key-reused` para `IDEMPOTENCY_KEY_REUSED`), `title`, `status`, `detail`, `code` y `requestId`. La validación por campo agrega `errors` con `field`, `code` y `message`.
- La app decide solo con `code`.
- Cada módulo define sus errores de negocio en Python; el adaptador HTTP del BFF los traduce.
- API Gateway HTTP genera respuestas `{"message": ...}` que no se pueden personalizar. El cliente de React Native las normaliza a `GATEWAY_UNAUTHORIZED`, `GATEWAY_THROTTLED` y `GATEWAY_UNAVAILABLE`, y toma el `requestId` de `apigw-requestid`.

## Contratos internos y CI

- Comandos, consultas, eventos y `email-request` son esquemas JSON versionados. Un `*.vN.schema.json` es inmutable una vez publicado en `master`; un cambio exige una versión nueva.
- La CI ejecuta `oasdiff breaking` contra la rama destino y valida los ejemplos sintéticos de cada esquema.
