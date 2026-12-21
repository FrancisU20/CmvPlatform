# ADR 0004: DEV en una cuenta AWS dedicada con zona DNS propia

## Estado
Aceptada

## Contexto
DEV compartía la cuenta AWS y la zona DNS con otras cargas (ADR 0001). Ahora cada producto tiene su propia cuenta. El entorno anterior solo guardaba datos sintéticos.

## Decisión
- DEV vive en una cuenta dedicada. La cuenta de despliegue es la variable `CMV_DEPLOY_ACCOUNT_ID`, no un valor en el workflow.
- La zona de `parentDomain` vive en esa cuenta y se delega con un registro NS desde la zona superior. No hay roles ni permisos entre cuentas.
- Las direcciones de DEV son `app-dev` y `api-dev` bajo `parentDomain`. La política de ejecución solo admite esos dos nombres y sus validaciones de certificado.
- Se conservan los controles del ADR 0001: un commit en `master` no equivale a administrador de la cuenta.
- El primer despliegue acepta la ausencia de `cmv-dev-app` solo cuando CloudFormation confirma que el stack no existe. Cualquier otro error detiene el workflow.
- Los tenants se recrean con el seed y las cuentas se registran de nuevo. No se migran datos ni secretos.
- La reversión a E1 queda cerrada, porque su revisión usa direcciones que esta cuenta no tiene.

## Consecuencias
- La zona agrega 0,50 USD al mes.
- Si la primera creación de `cmv-dev-app` falla, el stack queda sin salidas y el guard rechaza el reintento: un administrador lo borra antes de repetir.
- Riesgo residual: DEV es dueña de la zona, así que un administrador de DEV podría redirigir nombres de producción. Antes de crear producción hay que decidir si la zona se muda o si se delegan sus nombres.
