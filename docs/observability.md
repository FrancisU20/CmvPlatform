# Observabilidad

## Logs

- `backend/observability` emite JSON estructurado con Powertools Logger desde `entrypoints` y `adapters`. El dominio no depende de Powertools, CloudWatch ni ADOT.
- Campos permitidos: `timestamp`, `level`, `service`, `environment`, `operation`, `requestId`, `outcome`, `durationMs`, `errorCode`, `traceId`, `eventId` y `originRequestId`. El formateador descarta cualquier otro campo, incluido el texto del mensaje y las excepciones.
- Nunca se registran payloads completos, credenciales, cookies, tokens, cédulas o HMAC completos, fechas de nacimiento, imágenes, texto OCR, correos personales, IP ni mensajes crudos de integraciones o proveedores. La misma regla aplica a los spans.
- `operation` es el método más la ruta registrada en el BFF (por ejemplo `GET /web/session`), nunca el path crudo; una ruta inexistente se registra como `UNMATCHED`.
- Nivel `INFO` y retención de 7 días para logs técnicos de DEV. La auditoría de negocio vive en la tabla de cada módulo con su propia retención.
- Logs de acceso de API Gateway: `requestId`, `routeKey`, `status` y `responseLatency`.

## Correlación

| Tramo | Lleva |
|---|---|
| App → API Gateway → BFF | `requestId` = `requestContext.requestId` |
| BFF → módulos | Sobre `module-invocation.v1` con `requestId` y `traceparent` |
| Escritura → outbox | `originRequestId`, `eventId` y `traceparent` en el ítem |
| Relay → SQS | Atributos de mensaje `originRequestId`, `eventId` y `traceparent` |
| Consumidores | Su propia ejecución más `originRequestId` |

No se usan identificadores enviados por el cliente. En E1 se verifica en DEV qué cabecera recibe la app cuando API Gateway falla antes de invocar al BFF.

## Métricas y alarmas

Solo métricas nativas de Lambda, API Gateway y SQS, y cada alarma se justifica por el fallo que detecta. La cuota gratuita es de toda la organización de AWS, así que una alarma puede costar 0,10 USD al mes:

1. Mensajes en la DLQ del correo.
2. Mensajes en la DLQ del relay de cada módulo con outbox (`cmv-{ambiente}-organizations-relay-dlq` desde E2a).
3. Mensajes en la DLQ de cada cola de procesos (`cmv-{ambiente}-organizations-process-dlq` desde E2a; `households-process` después).
4. Antigüedad del mensaje más viejo de la cola de correo.
5. Errores `5xx` de la API.
6. `Errors` agregado de Lambda.

Las alarmas de DLQ avisan con al menos un mensaje visible. Recuperación después de corregir la causa:

- DLQ de procesos (`organizations-process-dlq`): recibe los mensajes que fallaron 5 veces. Se devuelven a `organizations-process` con el redrive de SQS.
- DLQ del relay (`organizations-relay-dlq`): recibe los lotes del stream que fallaron 10 veces. Solo guarda el shard y el rango de secuencias, no el mensaje, y el stream retiene 24 horas. El evento sigue en el ítem `OUTBOX#` de la tabla durante 7 días: se reenvía su atributo `message` a `organizations-process`. El gestor ignora las altas cerradas o de otro proceso, así que reenviar de más es seguro.
- Un alta que nadie recupera vence a los 30 días junto con los nombres, y la cuenta puede volver a inscribirse.

Sin métricas personalizadas, dashboards ni colas creadas solo para una alarma. Las alarmas avisan por el tema SNS `cmv-{ambiente}-alarms`, con suscripción de correo tomada del contexto `alarmEmail`. La alarma de `5xx` de la API (`cmv-{ambiente}-api-5xx`, al menos un error en 5 minutos) se crea solo en producción: en DEV el error lo ve quien prueba y queda en los logs. Las de colas y DLQ se agregan con cada cola, porque esos fallos son asíncronos y no se ven en la app. DEV tiene dos alarmas activas.

## Trazas

Las Lambdas del BFF y de los módulos tienen trazas activas de X-Ray con el muestreo por defecto, dentro del nivel gratuito. ADOT queda pendiente hasta que exista una capa para Python 3.14 en arm64; al adoptarlo se propaga `traceparent` W3C. Application Signals, Transaction Search y la exportación de métricas OpenTelemetry siguen desactivados. El recorrido BFF → Familia → outbox → SQS → Correo debe poder reconstruirse en CloudWatch solo con `requestId`.
