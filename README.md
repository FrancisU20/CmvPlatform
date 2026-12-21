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

DEV vive en su propia cuenta AWS (`493013782360`, us-east-1): recursos `cmv-*`, bootstrap propio (`CDKToolkit-cmvplat`) y rol `cmv-platform-deploy`, que solo confía en `master` de este repositorio.

Preparación única de una cuenta vacía, a mano y con credenciales de administrador:

- Crear la zona Route 53 de `parentDomain` en la cuenta y delegarla con un registro NS en la zona superior. Comprobar que resuelve antes de pedir certificados. Al retirar la zona, borrar primero ese NS.
- Crear el proveedor de GitHub: `aws iam create-open-id-connect-provider --url https://token.actions.githubusercontent.com --client-id-list sts.amazonaws.com`.

Después:

1. Preparar el bucket de assets del bootstrap sin permisos de escritura: `cdk bootstrap --qualifier cmvplat --cloudformation-execution-policies arn:aws:iam::aws:policy/ReadOnlyAccess`. El nombre del toolkit (`CDKToolkit-cmvplat`) sale de `infra/cdk.json`; nunca se usa el `CDKToolkit` de la cuenta.
2. `cdk deploy cmv-platform-access` con el contexto de abajo. Ese stack se despliega siempre con las credenciales de quien lo ejecuta, nunca con un rol del bootstrap, y su nombre queda fuera de `cmv-dev-*` para que los roles del bootstrap no puedan operarlo. Crea el rol `cmv-platform-deploy`, la política de ejecución `cmv-platform-cfn-execution`, el permissions boundary de la app `cmv-platform-boundary` y el de los roles del bootstrap `cmv-platform-bootstrap-boundary`.
3. `cdk bootstrap --qualifier cmvplat --cloudformation-execution-policies arn:aws:iam::<cuenta>:policy/cmv-platform-cfn-execution --custom-permissions-boundary cmv-platform-bootstrap-boundary --apply-permissions-boundary-to-all-roles`. El boundary impide que los roles del bootstrap operen stacks ajenos, que conservan sus propios roles de servicio, y luego `cdk deploy cmv-dev-certificates` con el mismo contexto.
4. Crear el parámetro de claves de sesión (ver Configuración).
5. Definir las variables del repositorio `CMV_DEPLOY_ACCOUNT_ID`, `CMV_PARENT_DOMAIN`, `CMV_HOSTED_ZONE_ID` y `CMV_ALARM_EMAIL` y desplegar con el workflow manual `Deploy` desde `master`; sin ellas, o con un stack desconocido, el workflow se detiene antes del synth. Si la primera creación de `cmv-dev-app` falla, el workflow rechaza el reintento con el marcador `None`: un administrador borra ese stack antes de repetir.
6. Cargar los tenants sintéticos de DEV a través del caso de uso `ProvisionTenant`: `uv run python -m organizations.adapters.simulated.seed_synthetic_tenants --table cmv-dev-organizations --region us-east-1`. El comando rechaza cualquier tabla que no sea la de Organizations en DEV y se puede repetir.

El rol de ejecución solo administra recursos `cmv-dev-*`, los registros de `app-dev` y `api-dev` con sus validaciones de certificado, y roles que lleven el boundary; niega cambios sobre distribuciones, pools de Cognito y certificados sin la etiqueta `Project=CmvPlatform`. API Gateway queda abierto a nivel de servicio. Los roles de la app llevan siempre el boundary.

Volver atrás un cambio que agrega exportaciones de `cmv-dev-data` (E2a exporta las tablas de Organizations y People y el stream) exige dos pasos con el workflow `Deploy` del commit anterior: primero solo `cmv-dev-app`, que deja de importarlas, y después `cmv-dev-data`. En el orden por defecto CloudFormation no borra exportaciones en uso y el rollback se detiene en `cmv-dev-data`.

Cambiar `parentDomain` reemplaza los certificados, que `cmv-dev-app` importa por referencia fuerte: primero se despliega `cmv-dev-app` sin dominio (sin `hostedZoneId`), luego `cmv-dev-certificates` y al final `cmv-dev-app` con el dominio nuevo. Para retirar todo, `cmv-dev-app` se borra antes que `cmv-dev-certificates`; el pool de Cognito, las tablas y el bucket web se conservan (`RETAIN`).

## Configuración

| Clave | Dónde | Uso |
|---|---|---|
| `cognitoDomainPrefix` | Contexto de CDK (opcional) | Prefijo del dominio legado mientras se prepara el corte de E1. Por defecto `cmv-dev-platform` |
| `parentDomain` | Contexto de CDK | Dominio padre de `app-dev` y `api-dev`. Sin él se usa el dominio sintético `cmvplatform.example`, válido solo para synth y tests; `hostedZoneId` sin `parentDomain` falla. |
| `hostedZoneId` | Contexto de CDK (opcional) | Zona Route 53 de `parentDomain`. Con él, `cmv-dev-certificates` emite y valida por DNS los certificados de `app-dev` y `api-dev`; sin él no hay dominios propios |
| `githubRepository` | Contexto de CDK (opcional) | Sujeto inmutable `dueño@idDueño/repositorio@idRepositorio` en el que confía el rol `cmv-platform-deploy` (`gh api repos/<dueño>/<repo>/actions/oidc/customization/sub`). Sin él no se sintetiza `cmv-platform-access`; con él también se exige `hostedZoneId` |
| `alarmEmail` | Contexto de CDK (opcional en synth y tests; el workflow exige la variable `CMV_ALARM_EMAIL`) | Correo suscrito al tema `cmv-{ambiente}-alarms`. AWS envía un correo de confirmación que hay que aceptar; sin suscripción, la alarma existe pero no avisa |
| `/cmv/{ambiente}/notifications/brevo-api-key` | SSM SecureString con la clave `aws/ssm` | Clave de API de Brevo del gestor de correo (E4). La crea a mano el dueño de la cuenta de Brevo; nunca va al repositorio |
| `@aws-cdk/core:bootstrapQualifier` y `toolkitStackName` | `infra/cdk.json` | `cmvplat` y `CDKToolkit-cmvplat`: bootstrap de CDK propio de CmvPlatform, separado del de la cuenta |
| `/cmv/{ambiente}/app-bff/session-keys` | SSM SecureString con la clave `aws/ssm` | JSON `{"activeKeyId": "...", "keys": {"<id>": "<base64 de 32 bytes>"}}`. Se crea a mano en la etapa B; CDK solo da permiso de lectura |
| `EXPO_PUBLIC_MOBILE_API_BASE_URL` | Variable pública de la app móvil | URL HTTPS del BFF en DEV |
| `EXPO_PUBLIC_DEFAULT_TENANT_ID` | Variable pública de la app | Iglesia de entrada en ausencia de enlace. En DEV el workflow publica Iglesia Sintética Norte (`6f1b8d0e-0000-4000-8000-0000000a0001`) |
| `CMV_EDGE_ORIGIN_PROOF` | Secreto GitHub Actions | Valor aleatorio base64url de al menos 43 caracteres. El workflow lo pasa como parámetro NoEcho a CloudFront y al BFF de DEV |

Rotar la clave de sesión: agregar una clave nueva al JSON, cambiar `activeKeyId`, publicar una versión nueva de la Lambda para que todas las instancias lean el mismo juego de claves, y retirar la anterior cuando venzan las sesiones emitidas con ella (12 horas en web y hasta 30 días en móvil). Una sesión sellada con una clave retirada responde 401 y se borra.

## Corte de identidad de E1 a E2b en DEV

Histórico: la cuenta actual nació con E2b y `verify-identity-phase.sh` rechaza esta fase.

1. Confirmar que el pool mantiene correo como nombre de usuario, y verificar que las cuentas sean compatibles con la normalización del correo. Proveer el secreto `CMV_EDGE_ORIGIN_PROOF` en el registro de secretos del workflow. El corte requiere autorización explícita.
2. Ejecutar `Deploy` con `cmv-dev-identity cmv-dev-app` y `prepare_identity_cutover` activado. El BFF ya importa el cliente móvil nuevo. Se conservan temporalmente los exports del cliente y dominio legados para que CloudFormation pueda retirar los imports antiguos. Durante esta fase la autenticación nueva permanece cerrada.
3. Ejecutar los mismos stacks con `prepare_identity_cutover` desactivado. CloudFormation retira el cliente móvil público y el dominio de E1 antes de activar las rutas nuevas, y publica la app web. Se requiere volver a iniciar sesión.
4. Verificar el registro sintético, el inicio de sesión, la sesión móvil y el alta desde la app.

### Reversión a E1

No disponible: la revisión de E1 usa otras direcciones y la cuenta actual nunca la tuvo. `verify-identity-phase.sh` rechaza también `pause` y `restore` antes de cambiar AWS. Los pasos siguientes quedan como referencia hasta retirar esa maquinaria.

1. Ejecutar `Deploy` desde `master` con `identity_recovery=pause`, `stacks=cmv-dev-app` y `prepare_identity_cutover=false`. AppStack conserva el cliente móvil directo y publica el marcador `paused` con las rutas de identidad E2b cerradas.
2. Ejecutar `Deploy` con `identity_recovery=restore`, `stacks=cmv-dev-identity cmv-dev-app` y `prepare_identity_cutover=false`. El workflow verifica el cierre por HTTPS, aplica el puente de Identity con los exports de ambas revisiones, restaura AppStack de E1 y por último restaura IdentityStack de E1 desde el SHA fijo. Publica la web E1 después de verificar la redirección de inicio de sesión.
3. Probar inicio y renovación de una cuenta sintética existente. Para móvil, volver a compilar E1 con `EXPO_PUBLIC_MOBILE_API_BASE_URL`, `EXPO_PUBLIC_COGNITO_ISSUER` y el nuevo `EXPO_PUBLIC_MOBILE_CLIENT_ID` del cliente legado recreado. La reversión conserva el pool y deja cerrado el autorregistro de E1 en DEV.

## Reglas

- Solo datos sintéticos en el repositorio, en CI y en DEV.
- Dependencias con al menos 14 días de publicadas (`exclude-newer` en `pyproject.toml` y `before` en `.npmrc`).
- Ningún despliegue, cuenta AWS, cambio de DNS ni servicio de pago sin aprobación explícita.
