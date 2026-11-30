# CmvPlatform

Plataforma multiiglesia y multisede. Casa Más Vida es el primer piloto.

## Estructura

| Ruta | Contenido |
|---|---|
| `apps/member_app/` | App React Native (web, iOS y Android) |
| `backend/app_bff/` | BFF único para web y móvil, con el contrato OpenAPI |
| `backend/organizations/`, `backend/people/`, `backend/households/`, `backend/document_verification/`, `backend/notifications/email/` | Módulos de negocio en Python con arquitectura hexagonal |
| `backend/observability/`, `backend/messaging/` | Paquetes compartidos de logs y de eventos |
| `infra/` | Infraestructura como código con AWS CDK en Python |
| `tools/` | Herramientas de CI |
| `docs/` | Arquitectura, estándar HTTP y observabilidad |

## Comandos

```bash
uv sync --all-packages
npm ci
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run lint-imports
uv run pytest
npm run typecheck && npm run lint && npm test
npm run synth
```

`npm run synth` genera las plantillas de CloudFormation sin credenciales ni despliegue. El empaquetado de cada Lambda instala las dependencias desde `uv.lock` para arm64 y copia solo las fuentes que elige `artifact_files`, así que el synth necesita red hacia PyPI.

## Configuración

| Clave | Dónde | Uso |
|---|---|---|
| `cognitoDomainPrefix` | Contexto de CDK (opcional) | Prefijo del dominio de Managed Login. Por defecto `cmv-dev-platform` |
| `appCertificateArn` | Contexto de CDK (opcional) | Certificado de `cmv-dev-app.codelabs.com` en us-east-1. Sin él, CloudFront no usa dominio propio |
| `apiCertificateArn` | Contexto de CDK (opcional) | Certificado de `cmv-dev-api.codelabs.com`. Sin él, no hay dominio propio para la ruta móvil |
| `/cmv/{ambiente}/app-bff/session-keys` | SSM SecureString con la clave `aws/ssm` | JSON `{"activeKeyId": "...", "keys": {"<id>": "<base64 de 32 bytes>"}}`. Se crea a mano en la etapa B; CDK solo da permiso de lectura |
| `EXPO_PUBLIC_MOBILE_API_BASE_URL`, `EXPO_PUBLIC_COGNITO_ISSUER` y `EXPO_PUBLIC_MOBILE_CLIENT_ID` | Variables públicas de la app | Datos no secretos de Cognito y de la API para la app móvil |

Rotar la clave de sesión: agregar una clave nueva al JSON, cambiar `activeKeyId`, publicar una versión nueva de la Lambda para que todas las instancias lean el mismo juego de claves, y retirar la anterior cuando venzan las sesiones (12 horas). Una sesión sellada con una clave retirada responde 401 y se borra.

## Reglas

- Solo datos sintéticos en el repositorio, en CI y en DEV.
- Dependencias con al menos 14 días de publicadas (`exclude-newer` en `pyproject.toml` y `before` en `.npmrc`).
- Ningún despliegue, cuenta AWS, cambio de DNS ni servicio de pago sin aprobación explícita.
