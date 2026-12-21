# ADR 0003 · Identidad propia desde la app

## Estado

Aceptado para E2b. El despliegue en DEV requiere autorización independiente.

## Contexto

E1 delegó la interfaz de identidad a Managed Login y la app móvil hablaba directamente con Cognito. E2b lleva registro, confirmación y reenvío, inicio, recuperación y cierre a pantallas de Casa Más Vida. Organizations sigue siendo dueño del alta y la membresía, y People del vínculo con la persona.

La síntesis y el preflight de DEV confirmaron un pool Essentials con `UsernameAttributes: [email]`, sin alias y con la sensibilidad a mayúsculas heredada. Se contaron cero cuentas. Cambiar el pool o su modo de inicio alteraría el identificador de cuenta que consumen People y Organizations.

## Decisión

- Conservar el pool, el emisor y los identificadores de cuenta. El BFF normaliza el correo antes de llamar a Cognito. Mantener el cliente confidencial web y crear uno confidencial para móvil. El BFF usa las operaciones de Cognito por API y resuelve los secretos en servidor.
- Web conserva la cookie `__Host-cmv_session` y el almacenamiento cifrado de JWT. Las mutaciones de identidad requieren JSON, `Origin` exacto y CSRF enlazado a una cookie temporal `__Host-`, firmada y de vida corta. La sesión autenticada recibe un secreto nuevo.
- Móvil conserva SecureStore y el autorizador JWT. El trigger de tokens V2.0 suprime el permiso de autoservicio Cognito del cliente móvil y añade el alcance de la API. El BFF valida el tipo del token, el cliente y la revocación. La revocación individual usa la familia del token y la global se aplica a la autenticación original aunque se renueve el token.
- Limitar independientemente correo canónico y origen. Para la web, confiar en la dirección emitida por CloudFront solo después de autenticar la distribución. Para móvil, usar la dirección del contexto del gateway. Las claves de los contadores son HMAC y expiran.
- En DEV, `PreSignUp` acepta el autorregistro de los clientes autorizados con el dominio canónico `@cmvplatform.example` y aplica confirmación y verificación automáticas. Se excluye de los demás ambientes. El registro en DEV sigue siendo público y queda acotado a datos sintéticos.
- Retirar los contratos OAuth de E1 en DEV y exigir reingreso. La excepción aprobada de OpenAPI cubre únicamente los diagnósticos de retiro de `GET /auth/login`, `GET /auth/callback` y `POST /auth/logout`. Se conserva la validación obligatoria de los demás contratos.
- Para establecer una contraseña en E2b, la app y el BFF requieren de 12 a 256 puntos de código Unicode, una letra A–Z y un dígito 0–9. Se admiten espacios entre caracteres. Cognito conserva la custodia de credenciales y su configuración. El inicio de sesión conserva compatibilidad con las contraseñas existentes. OpenAPI cubre las cuatro operaciones de registro y restablecimiento con el mismo patrón. Su cambio de compatibilidad se autoriza por operación.

## Corte y reversión

Concluido y retirado por el ADR 0004. Esta sección queda como registro de lo que se hizo.

Preparar y verificar localmente la infraestructura y las rutas. En DEV, mantener cerrado el flujo nuevo mientras el cliente móvil público de E1 y su dominio estén disponibles. Migrar primero las referencias entre stacks, retirar el acceso OAuth y verificar el cliente móvil nuevo antes de habilitar el registro. Las pruebas de activación verifican también el registro concurrente con variantes del mismo correo y el rechazo de tokens de E1.

Para revertir, el workflow de `master` pausa AppStack de E2b y comprueba por HTTPS el cierre de sus rutas de identidad. Después aplica un puente que conserva el cliente móvil directo y restablece los exports requeridos por E1 con OAuth cerrado. Restaura AppStack de E1 antes de restaurar IdentityStack de E1, liberando el import directo antes de retirarlo. El SHA de E1 se fija en el workflow. El pool se conserva, OAuth se habilita al final y el autorregistro E1 queda cerrado para limitar DEV a datos sintéticos.

Los cambios de la política de contraseñas de E2b se publican con AppStack y la web de la misma revisión. Para revertir solo esa política se restablecen ambos desde la revisión anterior de E2b. Las altas y credenciales ya creadas permanecen en Cognito.
