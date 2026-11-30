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
npm run typecheck && npm run lint
npm run synth
```

`npm run synth` genera las plantillas de CloudFormation sin credenciales ni despliegue.

## Reglas

- Solo datos sintéticos en el repositorio, en CI y en DEV.
- Dependencias con al menos 14 días de publicadas (`exclude-newer` en `pyproject.toml` y `before` en `.npmrc`).
- Ningún despliegue, cuenta AWS, cambio de DNS ni servicio de pago sin aprobación explícita.
