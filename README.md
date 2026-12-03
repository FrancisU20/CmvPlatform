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

## Cuenta y despliegue

DEV vive por ahora en la cuenta AWS de Codelabs (`945849363651`, us-east-1), sin compartir componentes: recursos `cmv-*`, bootstrap propio (`CDKToolkit-cmvplat`) y rol `cmv-platform-deploy`, que solo confía en `master` de este repositorio.

1. Una vez, a mano: `cdk bootstrap --qualifier cmvplat --toolkit-stack-name CDKToolkit-cmvplat` y `cdk deploy cmv-dev-deploy-access cmv-dev-certificates -c githubRepository=<dueño>/<repo> -c parentDomain=<dominio> -c hostedZoneId=<zona>`.
2. Crear el parámetro de claves de sesión (ver Configuración).
3. Definir las variables del repositorio `CMV_PARENT_DOMAIN` y `CMV_HOSTED_ZONE_ID` y desplegar con el workflow manual `Deploy` desde `master`; sin ellas el workflow se detiene antes del synth.

## Configuración

| Clave | Dónde | Uso |
|---|---|---|
| `cognitoDomainPrefix` | Contexto de CDK (opcional) | Prefijo del dominio de Managed Login. Por defecto `cmv-dev-platform` |
| `parentDomain` | Contexto de CDK | Dominio padre de `cmv-dev-app` y `cmv-dev-api`. Sin él se usa el dominio sintético `cmvplatform.example`, válido solo para synth y tests |
| `hostedZoneId` | Contexto de CDK (opcional) | Zona Route 53 de `parentDomain`. Con él, `cmv-dev-certificates` emite y valida por DNS los certificados de `cmv-dev-app` y `cmv-dev-api`; sin él no hay dominios propios |
| `githubRepository` | Contexto de CDK (opcional) | `dueño/repositorio` en el que confía el rol `cmv-platform-deploy`. Sin él no se sintetiza `cmv-dev-deploy-access` |
| `@aws-cdk/core:bootstrapQualifier` | `infra/cdk.json` | `cmvplat`: bootstrap de CDK propio de CmvPlatform, separado del de Codelabs |
| `/cmv/{ambiente}/app-bff/session-keys` | SSM SecureString con la clave `aws/ssm` | JSON `{"activeKeyId": "...", "keys": {"<id>": "<base64 de 32 bytes>"}}`. Se crea a mano en la etapa B; CDK solo da permiso de lectura |
| `EXPO_PUBLIC_MOBILE_API_BASE_URL`, `EXPO_PUBLIC_COGNITO_ISSUER` y `EXPO_PUBLIC_MOBILE_CLIENT_ID` | Variables públicas de la app | Datos no secretos de Cognito y de la API para la app móvil |

Rotar la clave de sesión: agregar una clave nueva al JSON, cambiar `activeKeyId`, publicar una versión nueva de la Lambda para que todas las instancias lean el mismo juego de claves, y retirar la anterior cuando venzan las sesiones (12 horas). Una sesión sellada con una clave retirada responde 401 y se borra.

## Reglas

- Solo datos sintéticos en el repositorio, en CI y en DEV.
- Dependencias con al menos 14 días de publicadas (`exclude-newer` en `pyproject.toml` y `before` en `.npmrc`).
- Ningún despliegue, cuenta AWS, cambio de DNS ni servicio de pago sin aprobación explícita.
