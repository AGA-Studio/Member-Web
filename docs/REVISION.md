# Criterios de revisión — Member+

Lo que un cambio no puede romper, en una página.

Este archivo lo lee `scripts/review_pr.py`, que comenta los PRs automáticamente. **No es la fuente de verdad**: la wiki manda (`wiki.neyzt.org`, colección `9no`) y este archivo es su resumen para revisar. Si aquí dice una cosa y la wiki otra, gana la wiki y esto se corrige.

> Última sincronización con la wiki: **1 de diciembre de 2026**.
> Fuentes: *Decisiones por validar*, *MVP*, *Registro de negocios: decisión*, *Requisitos de referencia*, más `AGENTS.md` y `docs/ARCHITECTURE.md` de este repositorio.
>
> Cambio de la wiki de ese día que este archivo refleja: **el alta pública de negocios se encendió en producción** (`REGISTRATION_ENABLED=true`, 1 dic 2026) después de que el aviso de privacidad se publicara y de que el frontend sirviera `/registro`. La casilla *¿Cómo se da de alta un negocio?* ya estaba cerrada desde el 24 nov y el MVP asumía «sin registro público»; el MVP, *Decisiones por validar* y *Registro de negocios: decisión* se corrigieron **primero en la wiki**, con su nota fechada, y solo después esta tabla y `docs/DEPLOY.md` sección 5 y `docs/ARCHITECTURE.md` sección «Alta de negocio». Lo que apareció al encenderla —**no hay recuperación de contraseña**— quedó como issue [#113](https://github.com/AGA-Studio/Member-Web/issues/113), no como decisión. El mismo día se corrigió otra parte de esa misma decisión: **el alta ya no exige prueba ni la aprobación de la plataforma**; cualquier plan público se asigna solo, con el cobro simulado, igual que en el panel (`registration_service.selectable` y el precio congelado en `unit_price_cents`).
>
> Cambio de la wiki del 18 de noviembre de 2026 que este archivo refleja: «Backend: imágenes» ganó la casilla *¿Cómo llega el logo del negocio al pase de Google Wallet y al correo de la tarjeta?* —el logo se sirve por `GET /api/v1/public/logo/{business_id}.png` como PNG cuadrado, **única excepción** a «bucket privado con URLs firmadas»— y quedó cerrada la marca del pase: `issuerName` = «Member+» y `programName` = nombre del negocio. La casilla se corrigió **primero en la wiki**, con su viñeta fechada, y solo después esta tabla y `docs/ARCHITECTURE.md`, `docs/STORAGE.md` y `docs/TESTING.md`.
>
> Cambio de la wiki del 17 de noviembre de 2026 que este archivo refleja: «¿Cómo se respalda?» ganó la viñeta *Restaurada desde el panel el 17 nov 2026* —`POSTGRES_DB` quedó en `memberplus`, el *Import backup* restauró el dump del 16 nov con los conteos idénticos y el drill a base desechable sigue siendo manual—. Igual que el cambio anterior: la casilla se corrigió **primero en la wiki**, con su nota fechada, y solo después esta tabla y `docs/DEPLOY.md` sección 11.
>
> Cambio del 15 de noviembre de 2026 que este archivo refleja: «¿Cómo se respalda?» pasó de «`pg_dump` diario + restic» a las dos capas actuales —backup nativo de Coolify para la base y `rclone copy` R2 → B2 para los objetos—. La casilla se corrigió **primero en la wiki**, con su nota fechada, y solo después se alinearon esta tabla y `docs/DEPLOY.md` sección 11.

## 1. Decisiones cerradas

Un PR no las contradice. Si de verdad hay que cambiarlas, se cambia primero la casilla en la wiki.

| Tema | Decisión | Cómo se ve en el código |
|------|----------|-------------------------|
| Multi-negocio | Un despliegue, muchos negocios dentro | `business_id` en cada tabla de negocio, tomado del token |
| Separación de datos | `negocio_id` desde el token, nunca del cliente | Dependencia `BusinessId`; el campo no aparece en schemas de entrada |
| Roles | `platform`, `admin`, `employee` | `Role`; el dueño de plataforma no ve datos de clientes |
| Niveles | Cada negocio define los suyos | Básico/Plata/Oro son solo plantilla inicial |
| Negocio al entrar | Por el usuario: el token lleva su negocio | Sin subdominios en el prototipo |
| Lector | Pertenece a un negocio, por código y token propio revocable | El login del empleado no sirve para el lector |
| Compra | Monto y concepto libre | Sin catálogo, sin inventario, sin artículos |
| Puntos | Historial de movimientos, no una columna del cliente | El saldo se calcula sumando movimientos (cerrada el 12 nov 2026) |
| Orden del cálculo | Descuento primero; puntos y cashback sobre lo ya descontado | Ver el ejemplo de la sección 4 |
| Beneficios simultáneos | Los tres aplican a la vez si el negocio los habilita | Descuento, puntos y cashback en la misma compra |
| Cashback | Se acumula y se aplica en la compra siguiente con aprobación del cliente | Saldo de cashback separado del de puntos |
| Subir de nivel | Por cobro | Mejor nivel = más beneficio y más costo |
| Vigencia | Precio por nivel (`price_cents`); meses configurables por negocio más adelante, renovación manual | Por ahora **12 meses fijos** (`VALIDITY_MONTHS`, corregida el 13 nov 2026); sin cobro automático |
| Pagos de membresía | Se registran en tabla simple | Monto, fecha, método y quién lo registró; sin pasarela |
| Planes del SaaS al alta *(cerrada el 1 dic 2026 en la wiki: [Decisiones por validar](https://wiki.neyzt.org/doc/decisiones-por-validar-vIwlwjifkU) → alta de negocio, más [Planes y límites](https://wiki.neyzt.org/doc/planes-y-limites-propuesta-N6li3rLh4C) y [Registro de negocios](https://wiki.neyzt.org/doc/registro-de-negocios-decision-Z5dzocmJW2), las tres con nota fechada)* | El negocio elige cualquier plan público y se le asigna solo; el cobro es simulado, no se pide aprobación | `registration_service.selectable` acepta todo plan `is_public`; sin prueba, el precio de lista se congela en `unit_price_cents`. Un plan oculto (Cadena) sigue siendo 422 `plan_invalid` |
| Cliente | No tiene cuenta | Solo administrador y empleado inician sesión |
| Tarjeta | Una sola entidad con nivel, estado y vigencia | Una tarjeta por cliente; sin tabla "membresía" aparte |
| Numeración | Id único global; se imprime un código corto aleatorio `MP-XXXXX`, único por negocio | 5 caracteres sin `0/O/1/I/L`; no es correlativo (corregida el 13 nov 2026) |
| Caja | QR impreso con código corto y tecleable | El QR lleva solo el código, no un UUID; si el lector falla se teclea |
| Identidad | **Sin reconocimiento facial en ningún punto** | Sin datos biométricos; se retiró RF-11. La foto del cliente se guarda **solo para mostrarse** (corregida el 16 nov 2026), se borra al cancelar la membresía y nunca se compara ni se analiza |
| Auth | JWT en cookie httpOnly y Argon2id | Sin NextAuth, sin Supabase |
| Migraciones | Alembic; la app no crea tablas | Cada cambio de modelo lleva su migración en el mismo commit |
| Ramas | `main` es la única rama de integración | Sin `develop`; PR siempre contra `main` |
| Despliegue | GHCR + `docker pull` en Coolify; **mergear a `main` despliega** (webhook al tag `latest`) | Migraciones en el entrypoint: si fallan, la API no arranca |
| Entornos | Uno solo: la demo **es** producción | Sin app de demo aparte; rollback con `sha-<7>` |
| Hostnames | App en `memberplus.neyzt.org`, API en `api-memberplus.neyzt.org` | Next reescribe `/api/*`: cookie de primera parte, sin CORS en producción. **Guion y no punto**: el SSL Universal de Cloudflare solo cubre un nivel de subdominio |
| Dueño de los datos | El negocio; Member+ solo los procesa | Dos avisos de privacidad |
| Respaldo | Base: backup nativo de Coolify → B2, diario. Objetos: `rclone copy` R2 → B2 en el host | El schedule usa **Specific databases → `memberplus`**; con *All databases* el dump arrastra el catálogo en vez de la base sola. Restauración probada el 17 nov 2026 con el *Import backup* del panel, que escribe en el `POSTGRES_DB` del contenedor (`memberplus`). Casilla y notas: «¿Cómo se respalda?» en *Decisiones por validar* |
| Imágenes | Bucket **privado**; en la base va la clave del objeto, nunca la URL | El navegador abre URLs firmadas de 1 h (`storage_service.public_url`). **Única excepción (18 nov 2026):** `GET /api/v1/public/logo/{business_id}.png` sirve el logo como PNG cuadrado para el pase de Google Wallet y el correo, que viven fuera de la sesión y sobreviven a la firma; el bucket sigue privado porque el API hace de proxy. El logo se guarda a 1024 px; las fotos siguen en 512 |

### Hallazgos ya decididos (H1–H7)

| Caso | Decisión |
|------|----------|
| Negocio suspendido (H1) | No inicia sesión: 403, y se cortan sus sesiones abiertas |
| Admin desactivándose (H3) | 400: un negocio no se queda sin administrador |
| Nombres (H5) | Mínimo 2 letras; letras con acentos y ñ, espacios, guion y apóstrofo |
| Enums (H7) | En minúscula (`admin`, `suspended`), igual que en la API |
| Logout (H2) | Revoca el token de esa sesión: cualquier copia responde 401 |
| Intentos de login (H4) | 5 fallidos por email → 429 y 15 minutos de bloqueo |
| Email duplicado concurrente (H6) | 409, sin cambios parciales |

## 2. Decisiones abiertas

**Cuatro casillas sin marcar**, las mismas cuatro de la wiki: verificación de correo al registrarse, frontend como cliente puro, placa del ESP32-S3 y Wi-Fi/energía/montaje. Desde la sincronización anterior también se cerró *Planes y cobro* (25 nov 2026, wiki: [Decisiones por validar](https://wiki.neyzt.org/doc/decisiones-por-validar-vIwlwjifkU)). Un PR no las resuelve: si el cambio las toca, se pide la decisión y no se asume. Lo que sigue entre paréntesis es lo que el MVP asume hoy, para que el código no se contradiga, no una decisión tomada.

| Abierta | Lo que asume el MVP |
|---------|---------------------|
| ~~Alta de negocio~~ *(cerrada el 1 dic 2026)* | Registro directo sin aprobación: `/registro` → `POST /registration/create`, con Turnstile y 5 altas por hora e IP. **Encendido en producción**; sin recuperación de contraseña ([#113](https://github.com/AGA-Studio/Member-Web/issues/113)) |
| ~~Planes y cobro~~ *(cerrada el 25 nov 2026; el alta asigna sola desde el 1 dic)* | Catálogo con límites en la tabla `plans`, `businesses.plan_id` y `unit_price_cents`; sin pasarela, con el cobro simulado. La plataforma puede asignarlo a mano y el admin cambiarlo desde *Plan y uso*. El alta asigna cualquier plan público |
| Verificación de correo al registrarse | No se verifica: el alta crea la cuenta y el negocio la usa |
| Frontend Next como cliente puro | Sí: sin rutas API propias en Next |
| Placa ESP32-S3 exacta | N16R8 con cámara, por confirmar antes de comprar |
| Wi-Fi, energía y montaje | Portal cautivo, fuente de 5 V 2 A, carcasa |

## 3. Fuera del alcance de lo que se construye ahora

~~Pantalla de registro de negocio y su aprobación~~ *(ya no aplica: se construyó y se encendió el 1 dic 2026; lo que sigue sin existir es la aprobación manual, que la decisión descartó)* · ~~planes y cobro (pantallas 5 y 14)~~ *(ya no aplica: el catálogo, los límites y las pantallas 5 y 14 se construyeron el 25 nov 2026; lo que sigue fuera es la **pasarela**, el cobro real y la facturación)* · usuarios (11) y dispositivos (12) · configuración (13) y detalle del negocio (4) · reconocimiento facial · catálogo o inventario · canje de puntos · portal del cliente · sucursales · app móvil · reportes.

## 4. Reglas con número

Ejemplo que debe salir bien (compra de $1,000 en nivel Oro):

```
descuento  = 1000 * 0.15            = 150   (primero)
base       = 1000 - 150             = 850
puntos     = sobre 850
cashback   = sobre 850
```

| Regla | Número |
|-------|--------|
| Login → panel | ≤ 2 s |
| Buscar tarjeta por código | ≤ 1 s |
| Registrar compra → comprobante | ≤ 2 s |
| Filas de otro negocio visibles | **0**, comprobado por prueba automática |
| `docker compose up` desde cero | ≤ 3 min, sin internet |
| Cobertura de `services/` | ≥ 60 % |
| Intentos fallidos de login por email | 5 → 429 y 15 min |
| Nombres de persona | mínimo 2 letras |

## 5. Lo que ya vigila `tests/rules/` — no lo reportes

Estas reglas son pruebas que corren en cada PR. Si el diff las rompe, CI se pone rojo solo; repetirlas en un comentario es ruido:

- `business_id` en schemas de entrada, o credenciales en schemas de salida.
- `async def` en `api/`, `core/`, `db/`, `models/`, `schemas/`, `scripts/`, `services/`.
- Rutas fuera de `/<recurso>/<acción>`, o endpoints fuera de `/api/v1`.
- Router creado y no registrado en `API_V1_ROUTERS`.
- Módulo con `BusinessId` sin prueba de aislamiento.
- Tabla de `models/` que no está en el `erDiagram`, o ruta que no está en la tabla de endpoints de `ARCHITECTURE.md`.

Tampoco son tema de este revisor: estilo y formato (Ruff), nombres, rendimiento, cobertura de pruebas y gusto personal.

## 6. Archivos compartidos

Tocarlos exige decirlo en el cuerpo del PR, porque otra rama en vuelo puede estar en lo mismo:

`main.py` · `core/` · `pyproject.toml` · `uv.lock` · `migrations/` · `.env.example` · `.github/workflows/` · `docker-compose.yml` · `tests/conftest.py` · `AGENTS.md` · `CLAUDE.md`
