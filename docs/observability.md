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

Solo métricas nativas de Lambda, API Gateway y SQS, dentro de la cuota gratuita de alarmas, que se verifica antes de activarlas:

1. Mensajes en la DLQ del correo.
2. Mensajes en la DLQ del relay.
3. Mensajes en la DLQ de `households-process`.
4. Antigüedad del mensaje más viejo de la cola de correo.
5. Errores `5xx` de la API.
6. `Errors` agregado de Lambda.

Sin métricas personalizadas, dashboards ni colas creadas solo para una alarma. Las alarmas avisan por el tema SNS `cmv-{ambiente}-alarms`, con suscripción de correo tomada del contexto `alarmEmail`. La alarma de `5xx` de la API (`cmv-{ambiente}-api-5xx`, al menos un error en 5 minutos) está activa desde la etapa D; las de colas y DLQ se agregan con cada cola.

## Trazas

La Lambda del BFF tiene trazas activas de X-Ray con el muestreo por defecto, dentro del nivel gratuito. ADOT queda pendiente hasta que exista una capa para Python 3.14 en arm64; al adoptarlo se propaga `traceparent` W3C. Application Signals, Transaction Search y la exportación de métricas OpenTelemetry siguen desactivados. El recorrido BFF → Familia → outbox → SQS → Correo debe poder reconstruirse en CloudWatch solo con `requestId`.
