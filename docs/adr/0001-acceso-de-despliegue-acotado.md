# ADR 0001: Acceso de despliegue acotado en una cuenta AWS compartida

## Estado
Aceptada. El ADR 0004 actualiza el contexto: DEV ya no comparte cuenta y se conservan los controles.

## Contexto
DEV comparte la cuenta AWS con otras cargas que tienen su propio bootstrap de CDK y cuyos stacks conservan roles de servicio con permisos de administrador. El bootstrap por defecto de CDK da `AdministratorAccess` al rol de ejecución de CloudFormation y permite al rol de despliegue operar cualquier stack de la cuenta. Con eso, un commit en `master` podría modificar o borrar recursos de otras cargas, o usar los roles de servicio de sus stacks.

## Decisión
- Bootstrap propio con calificador `cmvplat` y toolkit `CDKToolkit-cmvplat`, fijados en `infra/cdk.json`.
- El rol de ejecución usa `cmv-platform-cfn-execution`:
  - Administra recursos `cmv-dev-*` y registros `cmv-*` del dominio padre.
  - Solo crea roles que llevan `cmv-platform-boundary`.
  - Niega cambios sobre distribuciones de CloudFront, pools de Cognito y certificados sin la etiqueta `Project=CmvPlatform`.
- Todos los roles del bootstrap llevan `cmv-platform-bootstrap-boundary`, que limita CloudFormation a los stacks `cmv-dev-*` y `CDKToolkit-cmvplat`.
- Todos los roles de la app llevan `cmv-platform-boundary`.
- `cmv-platform-access` contiene el rol OIDC `cmv-platform-deploy` y las tres políticas:
  - Se despliega solo con credenciales de administrador, nunca con un rol del bootstrap.
  - Su nombre queda fuera del alcance del boundary del bootstrap.
- `cmv-platform-deploy` confía en el sujeto OIDC inmutable del repositorio y solo en `master`. Puede asumir los roles `cdk-cmvplat-*` y publicar la web.

## Consecuencias
- Los stacks y recursos de otras cargas quedan fuera del alcance de los despliegues de CmvPlatform. Se verificó con el simulador de IAM.
- Riesgo residual: API Gateway, las funciones y políticas de CloudFront y la creación de recursos de Cognito y ACM siguen permitidos a nivel de servicio.
- Un despliegue que necesite un permiso nuevo falla con AccessDenied. Para resolverlo se amplía la política en `infra/src/cmv_infra/execution_policy.py` y se vuelve a desplegar `cmv-platform-access` con credenciales de administrador.
- Mover CmvPlatform a una cuenta propia permite retirar estas restricciones.
