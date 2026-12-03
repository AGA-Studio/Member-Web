# Arquitectura del backend — Member+

Documentación del backend (este repositorio). Los diagramas están en [Mermaid](https://mermaid.js.org/) y se ven directamente en GitHub y en VS Code (con la extensión *Markdown Preview Mermaid Support*).

> El código está en inglés; esta documentación, en español. Cuando un nombre aparece `así`, es el nombre exacto en el código.

## 1. Vista general

Member+ es un SaaS multi-negocio: un solo despliegue atiende a varios negocios (`Business`). Cada dato de negocio lleva `business_id`, y ese valor **siempre sale del token** del usuario, nunca del cuerpo de la petición.

```mermaid
flowchart LR
    FE["Frontend<br/>Next.js<br/>(repo aparte)"]
    IOT["Lector de caja<br/>ESP32 / webcam"]
    SW["Swagger<br/>/docs"]

    subgraph API["Backend — FastAPI (este repo)"]
        direction TB
        R["api/v1/<br/>routers"]
        D["api/v1/dependencies.py<br/>auth · roles · business_id"]
        S["schemas/<br/>DTOs Pydantic"]
        M["models/<br/>tablas SQLModel"]
        DB["db/database.py<br/>engine · session"]
        C["core/<br/>config · cors · security"]
    end

    PG[("PostgreSQL 18<br/>:5433")]
    SQ[("SQLite<br/>respaldo")]

    FE -- "HTTP + cookie httpOnly" --> R
    IOT -- "HTTP + Bearer" --> R
    SW -- "HTTP + Bearer" --> R
    R --> D
    R --> S
    R --> M
    D --> DB
    M --> DB
    D --> C
    DB --> PG
    DB -. "si DATABASE_URL está vacío" .-> SQ
```

## 2. Estructura de carpetas

```mermaid
flowchart TB
    ROOT["Member-Web/"]
    ROOT --> MAIN["main.py<br/>create_app · lifespan · CORS · routers"]
    ROOT --> CORE["core/"]
    ROOT --> DBF["db/"]
    ROOT --> MOD["models/"]
    ROOT --> SCH["schemas/"]
    ROOT --> API["api/v1/"]
    ROOT --> SRV["services/"]
    ROOT --> SCR["scripts/"]
    ROOT --> MIGR["migrations/"]
    ROOT --> TST["tests/"]
    ROOT --> CFG["pyproject.toml · uv.lock · alembic.ini<br/>docker-compose.yml · .env"]

    CORE --> C1["config.py — Settings (lee .env)"]
    CORE --> C2["cors.py — setup_cors(app)"]
    CORE --> C3["security.py — Argon2id + JWT"]
    CORE --> C4["errors.py — ApiError · ErrorCode (code estable en errores)"]
    CORE --> C5["rate_limit.py — SlidingWindowLimiter (límites en memoria: por IP, usuario o negocio)"]
    DBF --> D1["database.py — engine · check_database_connection · get_session"]
    DBF --> D2["rls.py — Row Level Security: rol memberplus_tenant · activate"]
    MIGR --> MG1["env.py — conecta Alembic con settings y models"]
    MIGR --> MG2["versions/ — una migración por cambio"]
    MOD --> M1["business_model.py — Business, BusinessStatus"]
    MOD --> M2["user_model.py — User, Role"]
    MOD --> M3["enum_utils.py — enum_values (enums en minúscula)"]
    MOD --> M4["revoked_token_model.py — RevokedToken"]
    MOD --> M5["login_attempt_model.py — LoginAttempt"]
    MOD --> M6["tier_model.py — Tier, TierFinish"]
    MOD --> M7["customer_model.py — Customer (cliente y su tarjeta)"]
    MOD --> M8["purchase_model.py — Purchase (compra = movimiento = comprobante)"]
    MOD --> M9["card_delivery_model.py — CardDelivery (enlace a la tarjeta digital)"]
    MOD --> M10["card_email_model.py — CardEmail (envíos, para el límite)"]
    MOD --> M11["membership_payment_model.py — MembershipPayment, PaymentMethod, PaymentKind"]
    SRV --> SVL1["logo_service.py — subir · reemplazar · quitar el logo"]
    SRV --> SVB["business_service.py — nombre, vigencia y color del negocio del token"]
    SRV --> SVC["color_service.py — texto legible sobre el color (contraste WCAG)"]
    SRV --> SVL4["upload_service.py — reemplazar o quitar una imagen (logo y fotos)"]
    SRV --> SVL5["profile_service.py — foto de perfil del usuario en sesión"]
    SRV --> SVL2["image_service.py — validar · WebP 512 px sin EXIF"]
    SRV --> SVL3["storage_service.py — bucket S3 · URLs firmadas"]
    SRV --> SV1["auth_service.py — revocación de tokens · límite de login"]
    SRV --> SV2["tier_service.py — listar y editar niveles · reglas de rango"]
    SRV --> SV3["customer_service.py — clientes · código · estado · saldos · paginación"]
    SRV --> SV4["pricing_service.py — fórmula de caja (pura)"]
    SRV --> SV5["checkout_service.py — cobrar · comprobante · Idempotency-Key"]
    SRV --> SV6["movement_service.py — historial · totales · CSV"]
    SRV --> SV7["platform_service.py — negocios vistos por la plataforma"]
    SRV --> SV8["card_service.py — enlace · correo · tarjeta pública"]
    SRV --> SV9["email_service.py — SMTP con plazo máximo · bandeja en memoria"]
    SRV --> SV10["wallet_service.py — JWT de Google Wallet"]
    SRV --> SV11["payment_service.py — pagos de membresía"]
    SRV --> SV12["turnstile_service.py — Cloudflare Turnstile en el login"]
    SRV --> SV13["ai_service.py — chat del admin: herramientas de solo lectura"]
    SCR --> SC1["seed.py — 3 negocios demo (uno en el plan Gratis, lleno), usuarios, niveles, clientes, compras y un enlace"]
    SCR --> SC2["simulate.py — historial de demo en los tres negocios (--bulk; clientes nuevos solo en Aurora y Titán) y compra suelta para la tarea programada (--tick)"]
    SCH --> S1["user_schema.py — UserCreate · UserUpdate · UserResponse · MeResponse"]
    SCH --> S4["business_schema.py — BusinessUpdate · BusinessSummaryResponse"]
    SCH --> S2["token_schema.py — Token · TokenData"]
    SCH --> S3["validators.py — PersonName"]
    SCH --> S5["tier_schema.py — TierUpdate · TierResponse"]
    SCH --> S6["customer_schema.py — CustomerCreate · CustomerUpdate · CustomerResponse"]
    SCH --> S7["pagination_schema.py — PageResponse"]
    SCH --> S8["checkout_schema.py — CheckoutCreate · ReceiptResponse"]
    SCH --> S9["movement_schema.py — MovementResponse · MovementPageResponse"]
    SCH --> S10["platform_schema.py — PlatformBusinessResponse · PlatformBusinessDetailResponse · PlatformBusinessUpdate · PlatformSummaryResponse"]
    SCH --> S11["card_schema.py — CardLinkResponse · PublicCardResponse · CustomerCreatedResponse"]
    API --> A1["dependencies.py — CurrentUser · require_permission · BusinessId<br/>ensure_user_can_access"]
    API --> A2["auth_api.py — /auth"]
    API --> AL["logo_api.py — /logo"]
    API --> AB["business_api.py — /business"]
    API --> AP["profile_api.py — /user/photo y /user/password"]
    API --> AU["uploads.py — límite de 2 MB y códigos de error de las subidas"]
    API --> A3["user_api.py — /user"]
    API --> A4["tier_api.py — /tier"]
    API --> A5["customer_api.py — /customer"]
    API --> A6["checkout_api.py — /checkout"]
    API --> A7["movement_api.py — /movement"]
    API --> A8["platform_api.py — /platform"]
    API --> A9["chat_api.py — /chat"]
    API --> A9["card_api.py — /card (público, sin sesión)"]
```

## 3. Modelo de datos actual

Existen las tablas de autenticación, los niveles, los clientes con su tarjeta, las compras y la entrega de la tarjeta digital; `python -m scripts.seed` las llena con tres negocios de demo: Café Aurora y Gimnasio Titán, sus usuarios, sus niveles, sus clientes (12 y 2), sus compras (12 y 1) y un enlace activo a la tarjeta `MP-4F7K2` (imprime la URL al crearlo), más Abarrotes Sol en el plan `free` con 50 clientes y 2 usuarios (justo sus límites) y 12 compras, tres de ellas fuera de los 60 días que ese plan muestra. Para que la demo muestre un sistema vivo, `python -m scripts.simulate --bulk` agrega 84 días de compras retroactivas y 10 clientes a Aurora y a Titán (deterministas, idempotentes: se niega a correr dos veces), y `python -m scripts.simulate --tick` inserta una compra de «ahora» por minuto para la tarea programada de Coolify (ver DEPLOY.md, sección 4). El simulador no toca a Abarrotes Sol: ese negocio se queda clavado en el límite del plan `free`.

```mermaid
erDiagram
    plans ||--o{ businesses : "plan contratado"
    businesses ||--o{ users : "tiene"
    businesses ||--o{ tiers : "define"
    businesses ||--o{ customers : "tiene"
    tiers ||--o{ customers : "nivel actual"
    businesses ||--o{ purchases : "registra"
    customers ||--o{ purchases : "compra"
    users ||--o{ purchases : "cobra"
    tiers ||--o{ purchases : "nivel aplicado"
    customers ||--o{ card_deliveries : "enlace"
    customers ||--o{ card_emails : "envíos"
    customers ||--o{ membership_payments : "paga"
    users ||--o{ membership_payments : "registra"

    businesses {
        int id PK
        string name
        string logo_url "nullable"
        int validity_months "meses de vigencia; 12 por defecto"
        string primary_color "#rrggbb o null (azul de Member+)"
        enum status "trial | active | suspended"
        int plan_id FK "nullable: null = plan por defecto"
        datetime trial_ends_at "nullable; prueba del plan"
        int unit_price_cents "nullable; precio congelado al contratar"
        datetime created_at
    }

    plans {
        int id PK
        string key UK "free | counter | business | chain"
        string name
        int price_cents "mensual, MXN"
        int max_customers "null = sin límite"
        int max_users "null = sin límite"
        int max_devices "null = sin límite"
        int history_days "null = sin límite"
        bool images_enabled
        bool exports_enabled
        bool branding_enabled "color propio de la interfaz"
        bool ai_enabled
        int ai_messages_month
        int trial_days "0 = sin prueba"
        bool is_default "uno solo: Gratis"
        bool is_public "se ofrece en /plan/list"
        int sort_order
    }

    users {
        int id PK
        int business_id FK "null solo para role=platform"
        string name
        string email UK
        string hashed_password "Argon2id"
        enum role "platform | admin | manager | employee"
        bool is_active
        string photo_url "nullable; clave del bucket"
        datetime password_changed_at "nullable; tokens anteriores ya no valen"
        datetime created_at
    }

    customers {
        int id PK
        int business_id FK "índice"
        int tier_id FK "índice"
        string code "MP-XXXXX; único por negocio"
        string full_name
        string email "minúscula; único por negocio"
        string phone "nullable"
        datetime issued_at
        datetime valid_until "índice"
        datetime cancelled_at "nullable; irreversible"
        string photo_url "nullable; clave del bucket; se borra al cancelar"
        datetime created_at
    }

    purchases {
        int id PK "también id del comprobante"
        int business_id FK "índice"
        int customer_id FK "índice"
        int cashier_id FK "índice; users.id, sale del token"
        int tier_id FK "nivel aplicado"
        string tier_name "copia del nombre aplicado"
        enum tier_finish "copia del acabado aplicado"
        enum card_status "active | expired | cancelled al cobrar"
        string concept "nullable, máx. 120"
        int amount_cents "> 0"
        decimal discount_percent "aplicado; 0 si no hubo beneficios"
        int discount_cents
        int cashback_used_cents "≥ 0"
        int total_cents
        int points_earned
        int cashback_earned_cents
        int points_balance_after
        int cashback_balance_after_cents
        string idempotency_key "nullable; único por negocio"
        datetime created_at "índice"
    }

    tiers {
        int id PK
        int business_id FK "índice"
        string name "texto libre, máx. 60"
        enum finish "bronze | silver | gold | onyx"
        int price_cents "≥ 0; precio por vigencia, centavos MXN"
        decimal discount_percent "0 a 100, 2 decimales"
        int points_per_ten "≥ 0; puntos por cada $10"
        decimal cashback_percent "0 a 100, 2 decimales"
        datetime created_at
    }

    membership_payments {
        int id PK
        int business_id FK "índice"
        int customer_id FK "índice"
        int tier_id FK "nivel pagado"
        string tier_name "copia del nombre"
        enum kind "new | renewal"
        enum method "cash | card | transfer"
        int amount_cents "> 0"
        datetime period_start
        datetime period_end "vigencia que compró"
        int recorded_by FK "users.id, sale del token"
        datetime created_at "índice"
    }

    card_deliveries {
        int id PK
        int business_id FK "índice"
        int customer_id FK "índice"
        string token_hash UK "SHA-256 del token, hex"
        datetime created_at
        datetime revoked_at "nullable; al regenerar o cancelar"
        datetime last_sent_at "nullable"
    }

    card_emails {
        int id PK
        int business_id FK "índice"
        int customer_id FK "índice"
        datetime sent_at "índice; también los fallidos"
    }

    revoked_tokens {
        string jti PK "id único del JWT"
        datetime expires_at "índice; se purga al pasar"
        datetime revoked_at
    }

    login_attempts {
        string email PK "también emails que no existen"
        int failed_count
        datetime last_failed_at "índice"
        datetime locked_until "nullable"
    }
```

**Niveles (`tiers`).** Cada negocio define los suyos; el seed solo carga una plantilla (Bronce, Plata, Oro y Onyx en Café Aurora; Básico y Premium en Gimnasio Titán; y Básico, Frecuente y Vecino, de $0, $49 y $99, en Abarrotes Sol). `finish` es el acabado visual de la tarjeta y lo elige el negocio; el nombre es libre. Un beneficio en `0` equivale a deshabilitado para ese nivel. **El cliente sube de nivel pagando** (decisión "por cobro": mejor nivel = más beneficio y más costo), así que cada nivel tiene `price_cents` y no hay umbral de puntos; los puntos solo son un saldo. Los rangos se validan en `services/tier_service.py` (422 `tier_invalid`) y la base los repite con restricciones `CHECK` como última defensa.

`revoked_tokens` (H2) y `login_attempts` (H4) son tablas de seguridad, no datos de un negocio: no llevan `business_id` ni se relacionan con `users`. Se limpian solas: un token revocado se borra cuando ya habría expirado, y un registro de intentos se borra al iniciar sesión bien o cuando pasa la ventana de bloqueo.

### Roles

```mermaid
flowchart LR
    P["platform<br/>(nosotros)"] -- "ve estado y uso,<br/>no datos de clientes" --> B["Todos los negocios"]
    A["admin"] -- "administra" --> BA["Su negocio"]
    M["manager"] -- "caja, clientes e historial de" --> BA
    E["employee"] -- "opera la caja de" --> BA
```

Las rutas no preguntan por el rol sino por un **permiso** (`require_permission(Permission.X)`, en `api/v1/dependencies.py`). Qué permisos tiene cada rol vive en un solo lugar, `core/permissions.py` (issue #72), y `/auth/me` devuelve la lista en `permissions` para que el frontend muestre u oculte por permiso, no por nombre de rol.

| Permiso | Qué abre | platform | admin | manager | employee |
|---------|----------|:--------:|:-----:|:-------:|:--------:|
| `checkout` | Cobrar en caja y leer sus comprobantes | | ✅ | ✅ | ✅ |
| `receipts.all` | Leer cualquier comprobante del negocio, no solo los propios | | ✅ | ✅ | |
| `customers.lookup` | Buscar una tarjeta por su código | | ✅ | ✅ | ✅ |
| `customers.manage` | Listar, crear, editar, renovar y cancelar clientes; foto, pagos y enlace de la tarjeta | | ✅ | ✅ | |
| `movements.read` | Historial de compras, sus totales y el CSV | | ✅ | ✅ | |
| `tiers.read` | Ver los niveles | | ✅ | ✅ | ✅ |
| `tiers.manage` | Editar los niveles | | ✅ | | |
| `users.manage` | Usuarios del negocio | | ✅ | | |
| `business.manage` | Nombre, vigencia, color y logo | | ✅ | | |
| `ai.chat` | Chat de IA de solo lectura sobre su negocio | | ✅ | | |
| `platform` | Panel de plataforma (estado y uso, nunca datos) | ✅ | | | |

Los roles son fijos en código a propósito: un negocio chico no tiene quién administre permisos por usuario. El rol se fija al crear el usuario y no se cambia después.

### Estados de un negocio

```mermaid
stateDiagram-v2
    [*] --> trial: alta (por seed en el MVP)
    trial --> active: aprobado
    active --> suspended: suspender
    suspended --> active: reactivar
    trial --> suspended: suspender
```

| Estado | ¿Sus usuarios pueden entrar? |
|--------|------------------------------|
| `trial` | Sí |
| `active` | Sí |
| `suspended` | **No**: 403 `Business suspended` en el login y en cualquier petición, aunque ya tengan sesión abierta |

En la base los valores de los `ENUM` se guardan en minúscula (`'admin'`, `'suspended'`), igual que en la API. Ver [MIGRATIONS.md](MIGRATIONS.md#7-migraciones-existentes).

### Planes (issue #70)

`plans` es un catálogo global, sin `business_id` (no lleva RLS; el rol del negocio solo puede leerlo). Cada negocio apunta a uno con `businesses.plan_id`. Lo que aplica en este momento es el **plan efectivo**, que se calcula al leer (`plan_service.effective_plan`) y nunca con un job:

```mermaid
flowchart LR
    B["businesses"] --> P{"¿plan_id?"}
    P -- "null" --> D["plan por defecto<br/>(Gratis)"]
    P -- "sí" --> T{"¿trial_ends_at?"}
    T -- "null" --> C["plan contratado"]
    T -- "en el futuro" --> C
    T -- "ya pasó" --> D
```

- `status` es acceso y el plan son capacidades: que termine la prueba no suspende al negocio, no borra nada ni apaga tarjetas emitidas.
- Los números del catálogo (`plan_service.CATALOG`) son la sugerencia de arranque de *Planes y límites: propuesta* en la wiki; los fija el equipo. Cambiarlos es una migración nueva, porque el catálogo es dato: la migración `613f061889d5` lleva su propia copia.
- Los negocios que existían antes de esa migración quedaron en el plan `business` sin prueba, para no cerrarles nada de lo que ya usaban. El seed pone a Café Aurora en `business`, a Gimnasio Titán en `counter` y a Abarrotes Sol en `free` (50 clientes y 2 usuarios: justo en el límite, sin prueba, para poder demostrar el 409 `limit_reached` y el 403 `plan_required` con datos reales).
- Las pruebas cargan el catálogo con `plan_service.ensure_catalog` después de limpiar la base, porque `create_all` crea la tabla vacía.

**Lo que el plan limita** (siempre con el plan efectivo; un campo `null` es sin límite):

| Límite | Dónde se revisa | Respuesta |
|--------|-----------------|-----------|
| `max_customers` (tarjetas no canceladas) | `customer_service.create_customer` | 409 `limit_reached` |
| `max_users` (usuarios activos) | `/user/create` y `/user/{user_id}/update` al reactivar | 409 `limit_reached` |
| `images_enabled` | `/logo/update`, `/customer/{customer_id}/photo/update`, `/user/photo/update` (dependencia `require_plan_feature`) | 403 `plan_required` |
| `exports_enabled` | `/movement/export` | 403 `plan_required` |
| `branding_enabled` | `/business/update` cuando `primary_color` llega con un valor **distinto** al guardado | 403 `plan_required` |
| `history_days` | `/movement/list` (y su `summary`) y `/movement/export` filtran desde hace N días | Sin error: las compras más viejas no salen |

- El permiso se revisa antes que el plan: un employee ve el 403 de permiso, no una invitación a subir de plan.
- Cancelar una tarjeta o desactivar un usuario libera su lugar. Bajar de plan no borra nada: solo impide agregar más.
- La marca sigue la misma regla: bajar de plan no borra `primary_color`, solo deja de pintarse (panel, caja y tarjeta pública vuelven al azul de Member+). Reenviar el mismo color no da 403, para que guardar el nombre en Configuración no falle.
- `history_days` nunca toca saldos: puntos y cashback se calculan con todos los movimientos.
- El dueño de plataforma no tiene negocio y no lo limita ningún plan. `max_devices` y la IA aún no se revisan: no hay módulo que limitar.

**Quién ve y cambia el plan:**

- El admin ve el de su negocio en `GET /plan/summary`: el plan efectivo, el asignado, la prueba y el uso contra cada límite. El frontend lo usa para mostrar «3 de 50 clientes» antes de que salga un `limit_reached`.
- La plataforma lo ve en la lista y el detalle de `/platform/business` y lo cambia a mano con `PATCH /platform/business/{business_id}/update` (`plan_id` y `unit_price_cents`), porque no hay pasarela de pagos. Asignar un plan termina la prueba: el plan queda contratado. El nuevo plan aplica en la siguiente petición; bajar de plan no borra nada.
- El admin también puede cambiarlo desde *Plan y uso* con `PATCH /plan/update`, **solo con `PLAN_SELF_SERVICE_ENABLED` encendido** (apagado por defecto). El pago es simulado en el frontend: no hay cobro, así que encendido en producción cualquier admin pasaría a un plan de pago sin pagar. Es la misma regla que el alta: los planes públicos se asignan solos, en el registro y aquí, con el cobro simulado.

```mermaid
flowchart TD
    R["PATCH /plan/update"] --> S{"¿sesión y negocio activo?"}
    S -- "no" --> E1["401 / 403 business_suspended"]
    S -- "sí" --> P{"¿business.manage?"}
    P -- "no" --> E2["403 Permission denied"]
    P -- "sí" --> C{"¿can_change_plan?"}
    C -- "no" --> E3["403 plan_change_closed"]
    C -- "sí" --> B{"¿cuerpo válido?"}
    B -- "no" --> E4["422 por campo"]
    B -- "sí" --> V{"¿plan existe y es público?"}
    V -- "no" --> E5["422 plan_invalid"]
    V -- "sí" --> U{"¿mismo plan y sin trial_ends_at?"}
    U -- "sí" --> E6["409 plan_unchanged"]
    U -- "no" --> OK["assign + commit → 200 resumen"]
```

- `can_change_plan` (en `/plan/summary`, en la respuesta de `/plan/update` y en el `plan` del detalle de plataforma) es `true` solo con el interruptor encendido **y** un plan asignado público, o ninguno. Un negocio en un plan oculto (Cadena, asignado a mano con precio pactado) no lo cambia solo: perdería ese precio y no podría regresar.
- La revisión de `can_change_plan` es una dependencia de la ruta, así que responde antes de validar el cuerpo. Si falla cualquier paso, no se escribe nada.
- Reutiliza `plan_service.assign`: `unit_price_cents` queda en el precio de lista (0 en Gratis) y `trial_ends_at` en `null`. Cambiar durante la prueba la termina, aunque se elija el mismo plan (queda contratado), y no se concede otra. Con la prueba vencida, elegir el plan asignado lo contrata.
- Bajar de plan se permite aunque el uso pase de los límites nuevos; no se borra ni se desactiva nada, y las altas siguientes responden 409 `limit_reached`. Sin migración ni límite por IP: la ruta exige sesión y permiso.

### Alta de negocio (issue #69)

Registro directo, sin aprobación manual (wiki, *Registro de negocios: decisión*): `services/registration_service.py` y `api/v1/registration_api.py`.

```mermaid
sequenceDiagram
    participant W as Frontend /registro
    participant R as registration_api
    participant S as registration_service
    participant DB as PostgreSQL
    participant A as auth_api
    W->>R: POST /registration/create (+ X-Turnstile-Token)
    R->>R: REGISTRATION_ENABLED, límite por IP, Turnstile
    R->>S: register(datos)
    S->>DB: plan elegido (público, gratis o con prueba)
    S->>DB: ¿email en uso?
    S->>DB: INSERT negocio + admin + 3 niveles, un solo COMMIT
    alt índice único de email (carrera)
        S->>DB: ROLLBACK
        R-->>W: 409 email_taken
    else
        R-->>W: 201
    end
    W->>A: POST /auth/login (mismo correo y contraseña)
    A-->>W: cookie de sesión → panel
```

- Corre como dueño de las tablas, sin `rls.activate()`, igual que el login: el negocio no existe hasta el `COMMIT`. El aislamiento entra cuando el admin nuevo inicia sesión.
- Cualquier plan público se puede tomar en el alta, de pago incluido: el cobro es simulado, así que queda contratado y su precio de lista se congela en `unit_price_cents`, igual que cuando lo asigna el panel. Un plan con prueba no se contrata hasta que esta vence. Un plan oculto (Cadena, precio pactado a mano) sigue respondiendo 422 `plan_invalid`: solo lo asigna la plataforma.
- **Encendido en producción el 1 de diciembre de 2026** (`REGISTRATION_ENABLED=true`), después de publicar el aviso de privacidad (#75) y de que el frontend sirviera `/registro`; se verificó contra el API desplegado. Apagado por defecto en development y CI, donde la ruta responde 403 `registration_closed`. Sin verificación de correo en esta versión (punto abierto del equipo) y **sin recuperación de contraseña**: el alta crea la cuenta y el negocio la usa desde ese momento, así que una contraseña olvidada hoy solo se resuelve a mano en la base (issue [#113](https://github.com/AGA-Studio/Member-Web/issues/113)).

### Chat de IA del admin (issue #73)

Decisión en la wiki (*Agente de IA para admins: decisión*): `services/ai_service.py` y `api/v1/chat_api.py`. El backend habla con cualquier API compatible con `chat/completions` de OpenAI (hoy Opencode Go) por `httpx`, sin SDK. El modelo recibe cuatro herramientas, que son las consultas que ya existen; ninguna recibe el negocio, todas usan el `business_id` del token:

| Herramienta | Consulta | Equivale a |
|-------------|----------|------------|
| `customer_summary` | `customer_service.summary` | `GET /customer/summary` |
| `customer_lookup` | `customer_service.lookup` (sin `photo_url`) | `GET /customer/lookup` |
| `movement_list` | `movement_service.list_movements` (hasta 20, con totales; respeta `history_days`) | `GET /movement/list` |
| `tier_list` | `tier_service.list_tiers` | `GET /tier/list` |

```mermaid
sequenceDiagram
    participant F as Frontend (pestaña)
    participant API as POST /chat/send
    participant S as ai_service
    participant LLM as Proveedor (Opencode Go)
    F->>API: historial de la pestaña + session_id
    API->>API: permiso ai.chat · plan con IA · BusinessId
    API->>S: chat(session, business_id, datos)
    loop hasta AI_MAX_ROUNDS (3) y AI_TIMEOUT_SECONDS (20 s) en total
        S->>LLM: chat/completions (tools, x-opencode-session)
        LLM-->>S: tool_calls o respuesta
        S->>S: run_tool con el business_id del token
    end
    S-->>F: reply + session_id
    Note over S,LLM: apagado, sin red, lento o respuesta inválida → 503 ai_unavailable
```

- **Solo lectura.** Ninguna herramienta escribe ni calcula dinero. Una tarjeta de otro negocio responde `customer_not_found` al modelo, igual que el resto de la API.
- **Sin memoria.** El servidor no guarda la conversación: el navegador manda el historial de su pestaña (hasta 20 mensajes de hasta 2000 caracteres, el último del usuario). El `session_id` lo genera el backend en el primer turno y el frontend lo repite; viaja en la cabecera `x-opencode-session` (`AI_SESSION_HEADER` vacío la omite para otro proveedor).
- **Última vuelta sin herramientas.** En la última vuelta se manda `tool_choice: "none"`; si el modelo insiste, 503 en vez de un ciclo.
- **Modelo sin herramientas.** Con `AI_TOOLS_ENABLED=false`, el backend manda el resumen de clientes y los niveles en el mensaje de sistema y no ofrece herramientas; la ruta no cambia.
- **Degradación (RNF-06).** `AI_ENABLED` apagado (por defecto, CI y sin internet), sin modelo o sin key, o el proveedor falla o tarda: 503 `ai_unavailable`. Nada más del panel depende del chat.
- **Privacidad (RNF-02).** La pregunta y lo que consultan las herramientas viajan al proveedor. El aviso en el chat lo pinta el frontend; la key nunca se registra en logs.
- **Plan.** La ruta exige `ai_enabled` en el plan efectivo (403 `plan_required`). `ai_messages_month` todavía no se cuenta: con un modelo gratis no hace falta cuota.
- **Tope de uso.** Después del permiso y del plan, `usage_guard` cuenta cada mensaje en memoria (`core/rate_limit.py`): `AI_RATE_LIMIT_PER_MINUTE` por usuario (10) y `AI_RATE_LIMIT_PER_DAY` por negocio (200). Al pasarse, 429 `rate_limited` con `Retry-After`, sin llamar al proveedor. Una petición rechazada con 403 no gasta cupo. Los contadores se reinician con cada despliegue y no sustituyen a `ai_messages_month`.

### Imágenes: logo, foto del cliente y foto de perfil

Tres columnas guardan una imagen, y las tres siguen la misma regla (`services/upload_service.py`):

| Columna | Qué es | Clave en el bucket | Quién la cambia |
|---------|--------|--------------------|-----------------|
| `businesses.logo_url` | Logo del negocio | `businesses/{business_id}/logo/{uuid}.webp` | Admin del negocio (`/logo/update`) |
| `customers.photo_url` | Foto del cliente, **solo para mostrarse** en el panel y en la caja | `businesses/{business_id}/customers/{customer_id}/photo/{uuid}.webp` | Admin del negocio (`/customer/{customer_id}/photo/update`). **Se borra al cancelar la membresía** |
| `users.photo_url` | Foto de perfil | `businesses/{business_id}/users/{user_id}/photo/{uuid}.webp` (el dueño de plataforma, bajo `platform/users/…`) | Cada usuario la suya (`/user/photo/update`) |

La foto del cliente no tiene ningún uso biométrico ni de reconocimiento facial (RF-11 sigue fuera); se permitió el 16 nov 2026 solo para que el empleado reconozca al cliente en la caja.

`businesses.logo_url` guarda una **clave** del bucket (`businesses/{business_id}/logo/{uuid}.webp`) o una URL externa, nunca una URL firmada. La API la convierte al responder: las claves se vuelven URLs firmadas que caducan en 1 h, las URLs externas pasan tal cual y, sin almacenamiento configurado, las claves se reportan como `null`. La imagen subida se valida, se reduce a 512 px y se guarda como WebP sin metadatos. Por eso no hizo falta una tabla ni una migración nueva. Guía completa en [STORAGE.md](STORAGE.md).

```mermaid
flowchart LR
    UP["POST /api/v1/logo/update<br/>(admin)"] --> IMG["image_service<br/>JPEG/PNG/WebP · ≤ 2 MB<br/>→ WebP 512 px sin EXIF"]
    IMG --> ST["storage_service<br/>bucket S3 privado"]
    ST --> DB[("businesses.logo_url<br/>= clave")]
    DB --> ME["GET /api/v1/auth/me<br/>business.logo_url = URL firmada"]
```

## 4. Endpoints

Prefijo común: `/api/v1`. Documentación interactiva en `http://127.0.0.1:8000/docs`.

| Método | Ruta | Rol requerido | Qué hace |
|--------|------|---------------|----------|
| GET | `/health` | — | Estado de la API |
| POST | `/api/v1/auth/login` | — | Login con email y contraseña; deja cookie y devuelve el token. Tras 5 intentos fallidos por email responde 429 durante 15 min. Con `TURNSTILE_ENABLED` exige la cabecera `X-Turnstile-Token` (400 `turnstile_failed`) |
| POST | `/api/v1/auth/logout` | — | Revoca el token de esta sesión (cookie o Bearer) y borra la cookie. Las demás sesiones del usuario siguen abiertas |
| GET | `/api/v1/auth/me` | cualquier usuario activo | Usuario de la sesión, con su `photo_url` firmada, y su negocio (`business`: `id`, `name`, `logo_url`, `status`, `validity_months`, `primary_color`, `primary_foreground`; `null` para `platform`) y lo que incluye su plan (`plan`, issue #101; `null` para `platform`) |
| PATCH | `/api/v1/business/update` | admin | Configuración del negocio del token (pantalla 13): `name` (2 a 120 caracteres; se quitan los espacios sobrantes) `validity_months` (entero de 1 a 60) y `primary_color` (`#rrggbb`), todos opcionales; ausente no cambia nada y `null` tampoco, salvo en `primary_color`, donde quita el color. Cambiar el color exige `branding_enabled` en el plan efectivo: 403 `plan_required` con un valor distinto al guardado (reenviarlo o quitarlo siempre se permite). Responde el mismo `business` de `/auth/me`, con el color guardado aunque el plan no lo pinte. La vigencia nueva aplica a las tarjetas que se emitan o renueven después |
| POST | `/api/v1/user/photo/update` | cualquier usuario activo | Sube o reemplaza **su propia** foto de perfil (`multipart/form-data`, campo `file`). Mismas reglas y errores que `/logo/update`. Devuelve el usuario con `photo_url` firmada |
| POST | `/api/v1/user/photo/delete` | cualquier usuario activo | Quita su propia foto. Sin foto, responde 200 igual |
| POST | `/api/v1/user/password/update` | cualquier usuario activo | Cambia **su propia** contraseña: `current_password` y `new_password` (8 a 128). Cierra sus sesiones en otros equipos y renueva la cookie de esta. Devuelve el usuario. 400 `current_password_invalid`; los fallos cuentan para el bloqueo del login y, al llegar al tope, 429 `login_locked` |
| POST | `/api/v1/logo/update` | admin | Sube o reemplaza el logo del negocio del token (`multipart/form-data`, campo `file`). JPEG, PNG o WebP de hasta 2 MB; se guarda como WebP de 512 px sin metadatos y borra el anterior. Devuelve el negocio con `logo_url` firmada. 413 `image_too_large`, 422 `image_invalid`, 503 `storage_unavailable` |
| POST | `/api/v1/logo/delete` | admin | Quita el logo y borra el archivo. Repetirlo no cambia nada |
| GET | `/api/v1/user/list` | admin | Usuarios de su negocio |
| POST | `/api/v1/user/create` | admin | Crea un admin, manager o employee en su negocio |
| GET | `/api/v1/user/{user_id}` | admin | Detalle de un usuario de su negocio |
| PATCH | `/api/v1/user/{user_id}/update` | admin | Edita nombre, email, contraseña o `is_active`. Un admin no puede desactivarse a sí mismo (400). Una contraseña nueva cierra todas las sesiones abiertas de ese usuario; si es la del propio admin, la respuesta le renueva la cookie |
| GET | `/api/v1/tier/list` | admin, manager, employee | Niveles de su negocio, sin paginar, del más barato al más caro (`price_cents`), con `customers_count` |
| PATCH | `/api/v1/tier/{tier_id}/update` | admin | Edita `name`, `finish`, `price_cents`, `discount_percent`, `points_per_ten`, `cashback_percent` (todos opcionales). Fuera de rango → 422 `tier_invalid` |
| GET | `/api/v1/customer/list` | admin, manager | Clientes paginados por `full_name`. Filtros `q` (nombre, email o código), `level_id`, `status` (`active` \| `expiring` \| `expired` \| `cancelled`), `page`, `page_size` (8 por defecto, máx. 500). Una página que no existe devuelve la última |
| GET | `/api/v1/customer/summary` | admin, manager | Conteos `all`, `active` (incluye las por vencer), `expiring`, `expired`, `cancelled` |
| GET | `/api/v1/customer/lookup` | admin, manager, employee | Tarjeta por `code` (QR o tecleado; ignora espacios y mayúsculas). Responde también para vencidas y canceladas. 404 `customer_not_found` |
| POST | `/api/v1/customer/create` | admin, manager | Alta con `full_name`, `email`, `phone` y `level_id` opcionales. Genera `code`, `issued_at` y `valid_until` (+`validity_months` del negocio). Registra el primer pago (`payment_method` = `cash` \| `card` \| `transfer`, `cash` por defecto; `amount_cents`, por defecto el precio del nivel; 0 no registra pago). Con `send_card_email` (`true` por defecto) envía el enlace a la tarjeta; la respuesta agrega `card_email.status` (`sent` \| `failed` \| `pending` \| `skipped`) y un correo fallido no falla el alta. 409 `email_taken` |
| GET | `/api/v1/customer/{customer_id}` | admin, manager | Ficha del cliente |
| PATCH | `/api/v1/customer/{customer_id}/update` | admin, manager | Edita `full_name`, `email`, `phone` (`null` lo borra) o `level_id` (cambio de nivel). 409 `email_taken` |
| POST | `/api/v1/customer/{customer_id}/cancel` | admin, manager | Cancela la tarjeta, revoca su enlace y **borra su foto**; irreversible y repetirlo no cambia nada |
| POST | `/api/v1/customer/{customer_id}/photo/update` | admin, manager | Sube o reemplaza la foto del cliente (`multipart/form-data`, campo `file`), solo para mostrarse. JPEG, PNG o WebP de hasta 2 MB → WebP de 512 px sin metadatos. Devuelve el cliente con `photo_url` firmada. 404 si es de otro negocio, 409 `customer_cancelled`, 413 `image_too_large`, 422 `image_invalid`, 503 `storage_unavailable` |
| POST | `/api/v1/customer/{customer_id}/photo/delete` | admin, manager | Quita la foto del cliente. Sin foto, responde 200 igual |
| POST | `/api/v1/customer/{customer_id}/renew` | admin, manager | Renueva `validity_months` meses: desde `valid_until` si sigue vigente, desde hoy si venció. Cuerpo opcional: `level_id` (cambia de nivel), `payment_method`, `amount_cents` (por defecto el precio del nivel; 0 no registra pago). 409 `customer_cancelled` |
| GET | `/api/v1/customer/{customer_id}/payment/list` | admin, manager | Pagos de membresía del cliente, el más reciente primero, paginados: `kind` (`new` \| `renewal`), `method`, `amount_cents`, `level` {`id`, `name` con que se pagó}, `period_start`, `period_end`, `recorded_by_name` |
| POST | `/api/v1/customer/{customer_id}/card-link` | admin, manager | Enlace nuevo a la tarjeta digital (`url`, `expires_at` = `valid_until`); revoca el anterior. 409 `customer_cancelled` o `customer_expired` |
| POST | `/api/v1/customer/{customer_id}/card-link/send` | admin, manager | Envía por correo un enlace nuevo (`sent_to`, `last_sent_at`). 429 `card_email_rate_limited`, 502 `email_failed` |
| POST | `/api/v1/checkout/preview` | admin, manager, employee | Mismo cuerpo que `create`; calcula y no guarda nada |
| POST | `/api/v1/checkout/create` | admin, manager, employee | Registra la compra (`customer_id`, `amount_cents`, `concept` opcional, `use_cashback`) y devuelve el comprobante (201). Cabecera opcional `Idempotency-Key`. El cajero sale del token |
| GET | `/api/v1/checkout/{checkout_id}` | admin, manager, employee | Comprobante. El cajero solo ve los suyos; el admin y el manager, todos los del negocio (`receipts.all`) |
| GET | `/api/v1/movement/list` | admin, manager | Historial paginado, más reciente primero, con `summary` del conjunto filtrado (`count`, `collected_cents`, `discount_cents`, `cashback_used_cents`, más `daily` —una fila por día UTC con movimientos— y `top_customers`, los cinco que más pagaron). Filtros `q`, `customer_id`, `from`, `to` |
| GET | `/api/v1/movement/export` | admin, manager | Mismos filtros que `list`, sin paginar, como CSV descargable |
| GET | `/api/v1/platform/business/list` | platform | Negocios con su estado, `customers_count` y `logo_url` firmada (misma regla que `/auth/me`), con su plan efectivo (`plan_key`, `plan_name`) y `trial_ends_at`, paginados por nombre. Filtros `q` y `status`. Nunca datos de clientes |
| GET | `/api/v1/platform/business/summary` | platform | Resumen para el panel de plataforma: negocios por estado (`all`, `trial`, `active`, `suspended`), `customers_count` (tarjetas no canceladas) y `users_count` (usuarios activos) de todos los negocios. Solo conteos |
| GET | `/api/v1/platform/business/{business_id}` | platform | Detalle del negocio: lo de la lista más `validity_months`, `users_count` (usuarios activos) y `plan` (la misma forma que `/plan/summary`). 404 `business_not_found` |
| PATCH | `/api/v1/platform/business/{business_id}/update` | platform | Cuerpo con al menos uno de: `status` (`suspended` \| `active`), `plan_id` y `unit_price_cents`. Suspender corta las sesiones abiertas del negocio. `plan_id` asigna el plan a mano (sin pasarela), termina la prueba en curso y fija `unit_price_cents` al precio del plan si no se manda otro; cualquier plan del catálogo, también los ocultos. Responde el detalle. 404 `business_not_found`, 422 `plan_invalid` |
| GET | `/api/v1/card/{token}` | — (público) | Tarjeta pública del enlace: negocio (con su color si el plan incluye marca; `null` si no), nombre, código, nivel, vigencia y `wallet.google`. 404 `card_link_not_found` |
| GET | `/api/v1/card/{token}/google-wallet` | — (público) | `save_url` firmado para guardar la tarjeta en Google Wallet. 503 `wallet_unavailable` sin configuración |
| GET | `/api/v1/public/logo/{business_id}.png` | — (público) | Logo del negocio como PNG cuadrado de 1024 px con 15 % de margen: lo cargan el pase de Google Wallet, el correo de la tarjeta y la tarjeta pública (`/card/{token}`), que no pueden usar una URL firmada que caduca en 1 h. `Cache-Control` de un día (la URL lleva `?v=` con la huella de la clave). 404 sin logo, con negocio suspendido, sin almacenamiento o si el archivo no se puede leer |
| GET | `/api/v1/plan/list` | — (público) | Catálogo de planes que se ofrecen (`is_public`), del más barato al más caro: `key`, `name`, `price_cents`, límites (`max_customers`, `max_users`, `max_devices`, `history_days`; `null` = sin límite), capacidades (`images_enabled`, `exports_enabled`, `branding_enabled`, `ai_enabled`, `ai_messages_month`), `trial_days` e `is_default`. Igual para todos; no trae datos de ningún negocio |
| GET | `/api/v1/plan/summary` | admin | Plan del negocio de la sesión: `plan` (el efectivo, con la forma de `/plan/list`), `assigned_plan_key` (el guardado; difiere si la prueba venció), `trial_ends_at`, `trial_active`, `unit_price_cents`, `usage` (`customers` y `users`, cada uno con `used` y `limit`; `null` = sin límite) y `can_change_plan` (el admin puede cambiarlo desde el panel) |
| PATCH | `/api/v1/plan/update` | admin | El admin cambia el plan de su negocio (pago simulado en el frontend). Cuerpo `plan_id`. Responde lo mismo que `/plan/summary`. Termina la prueba en curso y fija `unit_price_cents` al precio del plan. 403 `plan_change_closed` (interruptor `PLAN_SELF_SERVICE_ENABLED` apagado o plan oculto), 422 `plan_invalid` (inexistente u oculto), 409 `plan_unchanged` (ya es el plan contratado, sin prueba) |
| POST | `/api/v1/registration/create` | — (público) | Alta de negocio (issue #69): `business_name`, `admin_name`, `email`, `password` y `plan_id` opcional (sin él, el plan por defecto). Crea en una transacción el negocio (`active`), su primer admin, tres niveles vacíos (Básico, Plata, Oro: $0 y sin beneficios) y el plan elegido, que puede ser de pago: el cobro es simulado. Un plan con prueba fija `trial_ends_at` y deja `unit_price_cents` vacío; uno de pago sin prueba queda contratado con `unit_price_cents` al precio de lista. Responde 201 con `business_id`, `name`, `email`, `plan`, `plan_key` y `trial_ends_at`. No emite sesión: en cuanto recibe el 201, el frontend inicia sesión solo con `/auth/login` y los mismos datos, así Turnstile, el bloqueo H4 y la cookie siguen un solo camino. 403 `registration_closed`, 429 `rate_limited`, 400 `turnstile_failed`, 422 `plan_invalid`, 409 `email_taken` |
| POST | `/api/v1/chat/send` | admin | Chat de IA de solo lectura sobre el negocio del token (issue #73). Cuerpo: `messages` (historial de la pestaña, 1 a 20, `role` = `user` \| `assistant`, el último del usuario) y `session_id` opcional. Responde `reply` y `session_id`. 403 `plan_required` si el plan no incluye IA, 429 `rate_limited` al pasar el tope por usuario y minuto o por negocio y día, 503 `ai_unavailable` si está apagado o el proveedor falla |

**Respuesta de `/auth/me`** (`MeResponse`): los campos de `UserResponse` más `business`, el resumen del negocio que el frontend muestra en el encabezado del panel y de la caja, y `plan` (`SessionPlanResponse`, issue #101): lo que incluye el plan efectivo del negocio (`images_enabled`, `exports_enabled`, `branding_enabled`, `ai_enabled`, `history_days`) y su `usage` (`customers` y `users`, cada uno con `used` y `limit`; `null` = sin límite), los mismos valores que `/plan/summary`. Lo ven todos los roles para que el frontend muestre los candados antes de intentar; no lleva precios ni datos de cobro, que siguen solo en `/plan/summary` (admin). El API sigue respondiendo 403 `plan_required` y 409 `limit_reached`: es solo un aviso. No incluye datos de clientes.

```json
{
  "id": 3,
  "business_id": 1,
  "name": "Luis Pérez",
  "email": "caja@cafe-aurora.mx",
  "role": "employee",
  "is_active": true,
  "created_at": "2026-11-12T23:28:01.536737Z",
  "photo_url": null,
  "business": { "id": 1, "name": "Café Aurora", "logo_url": null, "status": "active", "validity_months": 12, "primary_color": "#0062f2", "primary_foreground": "#ffffff" },
  "permissions": ["checkout", "customers.lookup", "tiers.read"]
}
```

**Configuración del negocio (`/business`).** Solo el rol `admin`, sobre el negocio de su token: la ruta no recibe id y un `id` o `business_id` en el cuerpo se ignora. Reglas (`services/business_service.py`):

- `PATCH /business/update` cambia `name`, `validity_months` y `primary_color`; lo que no se manda queda igual, y `null` también, salvo en `primary_color`: el color es opcional y `null` lo quita (vuelve el azul de Member+). Cambiar el color exige `branding_enabled` en el plan efectivo: con un valor distinto al guardado responde 403 `plan_required`; reenviar el mismo color o quitarlo siempre se permite, para que un negocio que bajó de plan pueda seguir guardando su nombre. El estado del negocio lo cambia solo la plataforma y el logo tiene sus propias rutas (`/logo`).
- `validity_months` se lee al emitir o renovar una tarjeta (`customer_service`), así que cambiarlo **no mueve** el `valid_until` de las tarjetas ya emitidas.
- `primary_color` se guarda en minúsculas (`#0062F2` → `#0062f2`); no acepta `#fff`, nombres ni transparencia (422). La respuesta agrega `primary_foreground`, el color de texto legible sobre él: blanco o negro, el que tenga más contraste según WCAG (`services/color_service.py`). El mejor de los dos siempre llega a 4.5:1 (AA), así que no se rechaza ningún color por contraste. Sin color, los dos son `null` y el frontend usa su azul. La tarjeta pública (`/card/{token}`) devuelve los mismos dos campos, pero con `null` cuando el plan no incluye marca, aunque el color siga guardado en el negocio.
- El rango de 1 a 60 meses y el nombre de 2 a 120 caracteres son validación de campo: un valor fuera responde 422 de FastAPI, sin `code`.

**Errores con código estable** (`core/errors.py`): cada error de negocio responde `{"detail": "...", "code": "..."}`. El frontend elige el mensaje por `code`, así que `detail` se puede redactar distinto sin romperlo. Se lanza con `ApiError(status_code, detail, code)`; `setup_error_handlers(app)` en `main.py` agrega `code` a la respuesta. Los 422 de validación de campos siguen con la forma de FastAPI (`detail` en lista, sin `code`), y los errores que no están en esta tabla (por ejemplo `Permission denied`) solo llevan `detail`.

| `code` | HTTP | Dónde se lanza |
|--------|------|----------------|
| `invalid_credentials` | 401 | `POST /api/v1/auth/login`: email o contraseña incorrectos |
| `login_locked` | 429 | `POST /api/v1/auth/login` y `/user/password/update`: email bloqueado por intentos (con `Retry-After`) |
| `user_inactive` | 403 | `ensure_user_can_access`: usuario desactivado (login y cada petición) |
| `business_suspended` | 403 | `ensure_user_can_access`: negocio suspendido (login y cada petición) |
| `not_authenticated` | 401 | `get_token_data` / `get_current_user`: sin sesión, token inválido, vencido o revocado |
| `email_taken` | 409 | `/user/create`, `/user/{user_id}/update` y `/registration/create`: email en uso |
| `tier_invalid` | 422 | `/tier/{tier_id}/update`: valor fuera de rango. `/customer/create` y `/customer/{customer_id}/update`: `level_id` inexistente, de otro negocio, o negocio sin niveles |
| `customer_not_found` | 404 | `/customer/lookup`, `/customer/{customer_id}` y sus acciones, `/checkout/create` y `/checkout/preview`: no existe o es de otro negocio |
| `amount_invalid` | 422 | `/checkout/create` y `/checkout/preview`: `amount_cents` fuera de 1 a 100 000 000. `/customer/create` y `/customer/{customer_id}/renew`: `amount_cents` fuera de 0 a 100 000 000. Un monto que no es entero es validación de campo (422 de FastAPI, sin `code`) |
| `checkout_not_found` | 404 | `/checkout/{checkout_id}`: no existe, es de otro negocio, o un cajero pide el comprobante de otro cajero |
| `idempotency_conflict` | 409 | `/checkout/create`: la `Idempotency-Key` ya se usó para otra compra (otro cliente, monto o concepto) |
| `customer_cancelled` | 409 | `/customer/{customer_id}/card-link`, `/send` y `/renew`: la tarjeta está cancelada |
| `customer_expired` | 409 | `/customer/{customer_id}/card-link` y `/send`: la tarjeta venció (el enlace no abriría) |
| `card_email_rate_limited` | 429 | `/customer/{customer_id}/card-link/send`: ya se envió hace menos de 1 minuto o 5 veces en una hora (con `Retry-After`) |
| `email_failed` | 502 | `/customer/{customer_id}/card-link/send`: el proveedor de correo falló |
| `card_link_not_found` | 404 | `/card/{token}` y `/google-wallet`: token desconocido, revocado, tarjeta vencida o cancelada, o negocio suspendido. Siempre el mismo cuerpo |
| `business_not_found` | 404 | `/platform/business/{business_id}` y `/update`: el negocio no existe |
| `wallet_unavailable` | 503 | `/card/{token}/google-wallet`: Google Wallet sin configurar en este entorno |
| `rate_limited` | 429 | `/card/...` y `/public/logo/...`: más de `CARD_RATE_LIMIT_PER_MINUTE` peticiones por minuto desde la misma IP. `/registration/create`: más de `REGISTRATION_RATE_LIMIT_PER_HOUR` intentos por hora desde la misma IP. `/chat/send`: más de `AI_RATE_LIMIT_PER_MINUTE` mensajes por minuto del mismo usuario o de `AI_RATE_LIMIT_PER_DAY` por día del mismo negocio. Siempre con `Retry-After` |
| `plan_invalid` | 422 | `/registration/create`: el plan no existe o es oculto (`is_public` apagado); un plan oculto lo asigna la plataforma. `/platform/business/{business_id}/update`: el `plan_id` no existe. `/plan/update`: el plan no existe o es oculto |
| `registration_closed` | 403 | `/registration/create` con `REGISTRATION_ENABLED` apagado |
| `plan_change_closed` | 403 | `/plan/update` con `PLAN_SELF_SERVICE_ENABLED` apagado o con un plan oculto asignado (`can_change_plan = false`) |
| `plan_unchanged` | 409 | `/plan/update`: el plan pedido ya es el contratado y no hay prueba que terminar |
| `limit_reached` | 409 | `/customer/create`, `/user/create` y `/user/{user_id}/update` al reactivar: el plan efectivo ya no admite otro cliente o usuario |
| `plan_required` | 403 | Subir imágenes, `/movement/export` o `/chat/send` con un plan que no incluye esa función |
| `current_password_invalid` | 400 | `/user/password/update`: la contraseña actual no coincide. Es 400 y no 401 para que el frontend no cierre la sesión; cuenta como intento fallido del login |
| `ai_unavailable` | 503 | `/chat/send`: `AI_ENABLED` apagado, sin modelo o key, o el proveedor no respondió bien en `AI_TIMEOUT_SECONDS` |
| `turnstile_failed` | 400 | `POST /api/v1/auth/login` y `POST /api/v1/registration/create` con `TURNSTILE_ENABLED`: falta `X-Turnstile-Token`, Cloudflare lo rechaza, es de otro hostname o `siteverify` no respondió en 5 s. `detail` también es `turnstile_failed`, como fija el contrato de la wiki |

Cada módulo nuevo agrega sus códigos a `ErrorCode` (`core/errors.py`).

**Respuesta de un nivel** (`TierResponse`). Los porcentajes salen como números JSON, no como texto:

```json
{
  "id": 3,
  "name": "Oro",
  "finish": "gold",
  "price_cents": 39900,
  "discount_percent": 15.0,
  "points_per_ten": 1,
  "cashback_percent": 3.0,
  "customers_count": 0
}
```

Reglas de `PATCH /tier/{tier_id}/update` (`services/tier_service.py`):

- `price_cents` de 0 a 100 000 000 ($1,000,000.00; 0 = nivel gratuito); `points_per_ten` de 0 a 1000; `discount_percent` y `cashback_percent` de 0 a 100 con máximo 2 decimales; `name` de 1 a 60 caracteres (se quitan espacios sobrantes). `finish` desconocido es validación de campo (422 de FastAPI, sin `code`).
- Dos niveles pueden costar lo mismo; el listado los desempata por `id`.
- Un campo en `null` cuenta como no enviado.
- El cambio aplica a compras nuevas; las anteriores guardan los valores que usaron.
- `customers_count` cuenta las tarjetas no canceladas de cada nivel, en una sola consulta (`GROUP BY`).
**Clientes y tarjetas (`customers`).** El cliente y su tarjeta son una sola fila: una tarjeta por cliente, con nivel, vigencia y estado. Los clientes no inician sesión.

- `code`: `MP-` más 5 caracteres al azar de un alfabeto sin `0/O` ni `1/I/L` (por ejemplo `MP-4F7K2`), único dentro del negocio. Es lo que lleva el QR y lo que se teclea en caja; la búsqueda ignora espacios y mayúsculas.
- `email`: se guarda en minúscula y es único por negocio (otro negocio puede tener el mismo).
- Vigencia: `validity_months` del negocio (12 por defecto; el admin lo cambia con `/business/update`) desde `issued_at`. El 31 pasa al último día de un mes más corto.
- Pagos de membresía (`membership_payments`, `services/payment_service.py`, DECISIÓN 9): el alta registra el primer pago en la misma transacción que la tarjeta. El monto es el `price_cents` del nivel salvo que el admin mande `amount_cents`; un monto de 0 (nivel gratuito) no registra pago. Guarda el nivel, el método, el periodo que compró y quién lo registró. Sin pasarela de pagos.
- Renovación (`/customer/{customer_id}/renew`): bloquea la fila del cliente, suma `validity_months` desde el `valid_until` vigente (no se pierden días pagados) o desde hoy si ya venció, puede cambiar de nivel y registra un pago `renewal` en la misma transacción. Una tarjeta cancelada no se renueva (409). El seed le da su pago `new` a cada cliente de demo en un nivel con precio.
- `status` no se guarda: `cancelled` si `cancelled_at` tiene fecha (irreversible, gana sobre todo), `expired` si `valid_until` ya pasó, si no `active`. `expiring_soon` marca las activas que vencen en 30 días o menos.
- Cambio de nivel: el admin lo asigna con `level_id` en `PATCH /customer/{customer_id}/update` (el nivel se paga en caja). Sin `level_id` al crear, entra al nivel más barato.
- `points_balance`, `cashback_balance_cents` y `last_purchase_at` se calculan sumando las compras del cliente (`customer_service.balances`), en una sola consulta por página de la lista.

**Caja (`purchases`).** Una compra es a la vez el movimiento y el comprobante (`Receipt.id == Movement.id`). Los saldos del cliente no son columnas: son la suma de sus compras.

Fórmula (`services/pricing_service.py`, puro y sin base de datos; el frontend la repite para el resumen en vivo):

```
discount_cents      = round_half_up(amount_cents * discount_percent / 100)
base_cents          = amount_cents - discount_cents
cashback_used_cents = use_cashback ? min(cashback_balance_cents, base_cents) : 0
total_cents         = base_cents - cashback_used_cents
points_earned       = floor(base_cents / 1000) * points_per_ten
cashback_earned     = round_half_up(base_cents * cashback_percent / 100)
```

Ejemplo de la rúbrica, $1,000.00 en Oro (15 %, 1 punto por $10, 3 %): descuento 15 000, base 85 000, total 85 000, 85 puntos y 2 550 centavos de cashback. Está probado en `tests/unit/test_pricing_service.py` y en `tests/api/test_checkout.py`.

- Puntos y cashback se ganan sobre `base_cents`: ya descontado y antes de restar el cashback usado (DECISIÓN 4). Los puntos se redondean hacia abajo; descuento y cashback, al centavo con mitad hacia arriba.
- Solo una tarjeta `active` recibe beneficios. Una vencida o cancelada paga el monto completo y no gana ni usa nada; el comprobante lo indica con `card_status` (DECISIÓN 3).
- `use_cashback` gasta como máximo el saldo y nunca más que la base: el total puede quedar en 0, nunca negativo.
- La compra guarda lo que se aplicó (nombre y acabado del nivel, `discount_percent`, `card_status`), y también los saldos que quedaron después de ella. Editar el nivel después no cambia comprobantes viejos.
- Mientras se escribe la compra, la fila del cliente queda bloqueada (`SELECT … FOR UPDATE` en PostgreSQL), así dos cobros simultáneos no gastan dos veces el mismo cashback.
- `Idempotency-Key` (cabecera opcional, de 1 a 64 caracteres) es único por negocio. Repetir la misma clave devuelve la compra ya creada (201 con `Idempotent-Replayed: true`) en vez de cobrar otra vez. La misma clave con otro cliente, monto o concepto → 409 `idempotency_conflict`. Si dos reintentos llegan a la vez, el índice único detiene uno y se devuelve la compra del otro.
- No existe el concepto de "caja" o lector registrado (DECISIÓN 6): cada compra guarda el cajero que la cobró (`cashier_id`, sale del token).

**Movimientos (`/movement`).** No hay tabla nueva: un movimiento es una compra vista desde el historial (`Movement.id == Receipt.id`). La compra es el único tipo de movimiento del MVP. Solo el admin lo ve.

- `list` y `export` aceptan los mismos filtros: `q` (nombre o código del cliente, sin distinguir mayúsculas; no busca en el correo), `customer_id`, `from` y `to` (fechas ISO, **inclusivas**; sin zona horaria se leen como UTC).
- Orden: más reciente primero (`created_at`, luego `id`). La paginación es la de `/customer/list`: una página más allá del final devuelve la última.
- `summary` suma **todo el conjunto filtrado**, no solo la página: `count`, `collected_cents` (suma de `total_cents`), `discount_cents` y `cashback_used_cents`. Se calcula con una sola consulta de agregados.
- Cada movimiento trae `cashier_name` (el usuario que cobró) en lugar de `register_name`: no existe el concepto de caja (DECISIÓN 6). `points_delta` es `points_earned` de la compra.
- Un `customer_id` de otro negocio no es error: no coincide con nada y la lista sale vacía.
- `export` responde `text/csv; charset=utf-8` con `Content-Disposition: attachment; filename="movimientos-AAAAMMDD.csv"` y BOM al inicio para que Excel lea los acentos. Columnas: Fecha (ISO UTC), Cajero, Cliente, Código, Concepto, Monto, Descuento, Total, Puntos, Cashback ganado, Cashback usado. Los importes van en pesos con dos decimales (`1000.00`). Un texto que empieza con `=`, `+`, `-` o `@` lleva un `'` delante para que la hoja de cálculo no lo ejecute como fórmula.

**Plataforma (`/platform`).** Solo el rol `platform`, que no pertenece a ningún negocio: ve todos los negocios, pero solo su estado y su uso. Ninguna respuesta lleva datos de clientes, usuarios ni compras (decisión cerrada); `users_count` es un conteo, no una lista. Lo único que cambia es el estado del negocio.

- `GET /platform/business/list` devuelve `id`, `name`, `logo_url`, `status`, `customers_count` y `created_at`, por `name` y luego `id`, con la paginación de las demás listas.
- Filtros: `q` (nombre del negocio, sin distinguir mayúsculas) y `status` (`trial`, `active`, `suspended`).
- `customers_count` cuenta las tarjetas **no canceladas**, con la misma regla que `customers_count` de un nivel. Sale de una sola consulta por página.
- `GET /platform/business/summary` suma todos los negocios: cuántos hay por estado y, en total, `customers_count` (tarjetas no canceladas, la misma regla de la lista) y `users_count` (usuarios activos de los negocios; el dueño de plataforma no cuenta). Incluye a los suspendidos. Son tres consultas de agregados y no devuelve nombres ni datos de nadie. La ruta se declara antes de `/business/{business_id}` para que `summary` no se lea como id.
- `GET /platform/business/{business_id}` agrega `validity_months` y `users_count` (usuarios activos del negocio; los desactivados no cuentan).
- `PATCH /platform/business/{business_id}/update` acepta `status` (solo `active` o `suspended`), `plan_id` y `unit_price_cents`; cualquier otro campo se ignora y un cuerpo sin ninguno de los tres es 422. `trial` responde 422: un negocio nace en prueba. Pedir el estado que ya tiene no es error (200 sin cambios). Asignar un plan termina la prueba (el plan queda contratado) y, sin `unit_price_cents`, toma el precio del plan; un `plan_id` inexistente es 422 `plan_invalid` y no cambia nada, ni el estado.
- Suspender no revoca tokens: `ensure_user_can_access` rechaza con 403 `business_suspended` el login y la siguiente petición de cualquier sesión abierta del negocio (H1). Reactivar (`active`) les devuelve el acceso; el dueño de plataforma no se ve afectado.

```mermaid
stateDiagram-v2
    [*] --> trial: alta (seed)
    trial --> active: PATCH update
    trial --> suspended: PATCH update
    active --> suspended: PATCH update
    suspended --> active: PATCH update
```

**Tarjeta digital (`card_deliveries`, `card_emails`, `/card`).** El cliente recibe un correo con un enlace a `{FRONTEND_PUBLIC_URL}/tarjeta/<token>`; esa página del frontend pide `GET /card/{token}`, dibuja la tarjeta y arma la imagen y el PDF en el navegador. Reglas (`services/card_service.py`):

- El token son 32 bytes aleatorios (`secrets.token_urlsafe(32)`); en la base solo se guarda su SHA-256. No se deriva del `code` ni del `id`.
- Un enlace activo por cliente: crear uno revoca el anterior. Como el token en claro no se guarda, **cada correo lleva un enlace nuevo** y revoca el que se copió o envió antes.
- El enlace vive lo que vive la tarjeta (DECISIÓN 10): no tiene vencimiento propio, `expires_at` es `valid_until`. Si se renueva la tarjeta, el enlace vuelve a abrir. Token desconocido, revocado, tarjeta vencida o cancelada, o negocio suspendido: siempre el mismo 404 `card_link_not_found`.
- Cancelar la tarjeta llena `revoked_at` de su enlace.
- `GET /card/{token}` solo devuelve negocio (`name`, `logo_url`, `primary_color`, `primary_foreground`; un logo guardado en el bucket sale como la ruta pública `/public/logo/{business_id}.png`, que no caduca), `full_name`, `code`, nivel (`name`, `finish`), `status`, `valid_until` y `wallet.google` (DECISIÓN 11). Nada de correo, teléfono, puntos, cashback ni ids.
- Las rutas `/card` no usan sesión ni cookie. Todas sus respuestas, errores incluidos, llevan `Cache-Control: no-store`, y cada IP tiene `CARD_RATE_LIMIT_PER_MINUTE` peticiones por minuto (30 por defecto; `core/rate_limit.py`, en memoria por proceso; la IP es la reenviada por el proxy gracias a `--proxy-headers`).

Correo (`services/email_service.py`):

- SMTP genérico por variables de entorno (`SMTP_HOST`, `SMTP_PORT`, `SMTP_TLS` = `none` \| `starttls` \| `ssl`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`). En desarrollo, Mailpit de `docker compose` (bandeja en `http://localhost:8025`). Sin `SMTP_HOST`, en desarrollo el correo solo se registra en el log y en una bandeja en memoria; en producción el envío falla.
- El envío corre en un hilo aparte y la petición espera como máximo 1.5 s (`SEND_DEADLINE_SECONDS`). Si el proveedor no termina a tiempo, el resultado es `pending` y el envío sigue en segundo plano.
- Asunto `Tu tarjeta de {negocio}`, remitente con el nombre del negocio y la dirección de `MAIL_FROM`. El cuerpo (texto y HTML) no lleva el código de la tarjeta, ni puntos ni saldo.
- Plantilla del cuerpo (`services/email_templates.py`, diseño aprobado en la wiki → *Identidad de marca* → *Correo de la tarjeta*): tarjeta blanca de 600 px, degradado de marca solo en el encabezado (igual que `/tarjeta`), franja con el acabado metálico del nivel (`bronze`, `silver`, `gold`, `onyx`) y un solo azul primario en el botón. El texto plano repite el mismo mensaje y el nivel.
- La plantilla no usa `<style>` ni CSS externo: todo va en atributos `style` y en tablas, cada degradado lleva `bgcolor` sólido de respaldo y el ancho va en el atributo de la tabla, porque Outlook renderiza con Word. El nivel llega por `_load`, que ahora trae también el `Tier`; `FRONTEND_PUBLIC_URL` arma la URL del wordmark (`{FRONTEND_PUBLIC_URL}/brand/logo-on-dark.png`, estático del frontend).
- El logo del negocio va al correo con la ruta pública `GET /api/v1/public/logo/{business_id}.png` (`logo_service.pass_logo_url`), que no caduca; una llave del bucket se firma con caducidad (`storage_service.public_url`) y el correo la sobrevive, así que esa URL no sirve. Sin logo, se dibuja la ficha con iniciales, que es texto y aguanta el bloqueo de imágenes.
- Límite por cliente: un correo por minuto y cinco por hora (`card_emails`; los intentos fallidos cuentan). El alta con `send_card_email` también cuenta.

Google Wallet (`services/wallet_service.py`):

- `save_url` es `https://pay.google.com/gp/v/save/<jwt>`. El JWT se firma con RS256 usando la llave de la cuenta de servicio (`iss` = su correo, `aud` = `google`, `typ` = `savetowallet`, `origins` = `GOOGLE_WALLET_ORIGINS`).
- El JWT lleva la `LoyaltyClass` del negocio (`<issuer>.business_<business_id>`) y el `LoyaltyObject` del cliente (`<issuer>.customer_<customer_id>`): Google crea los dos la primera vez que se guarda la tarjeta, así que el backend no llama a la API de Wallet. El QR del pase vale exactamente el `code`.
- El pase es una foto fija (DECISIÓN 13): no se actualiza si cambian el nivel o el nombre.
- Necesita `GOOGLE_WALLET_ISSUER_ID`, `GOOGLE_WALLET_SERVICE_ACCOUNT_JSON` y `GOOGLE_WALLET_LOGO_URL` (logo `https` para el pase si el negocio no tiene uno `https`). Si falta alguna, `wallet.google` es `false` y el endpoint responde 503 `wallet_unavailable`.
- `programLogo` es el logo del negocio vía `GET /api/v1/public/logo/{business_id}.png` (`logo_service.pass_logo_url`), un PNG cuadrado de 1024 px con 15 % de margen, que es lo que pide Google (mínimo 660×660, 1:1, recorte circular); si el negocio no tiene logo, se usa `GOOGLE_WALLET_LOGO_URL`. La URL es estable porque Google puede volver a pedir la imagen después de guardar el pase, y una firmada caduca en 1 h.
- El título del pase es fijo: `programLogo` → `issuerName` → `programName` → `hexBackgroundColor` (Google, *Loyalty Template*). `issuerName` se queda en `Member+` y `programName` es el nombre del negocio, así que el pase se lee «Member+ / Café Aurora»; poner el negocio en `issuerName` duplicaría el nombre (decisión del 17 nov 2026).


**Validación de nombres** (`PersonName`, `schemas/validators.py`): se quitan los espacios sobrantes; solo letras (con acentos y ñ), espacios, guion y apóstrofo; mínimo 2 letras y máximo 120 caracteres. Si no se cumple → 422.

**Convención de rutas:** `/<recurso en singular>/<acción>` (`/user/create`, `/user/list`, `/user/{id}/update`). Los módulos nuevos siguen la misma forma, por ejemplo `/customer/create`. Los subrecursos son `/platform/business/list` (la plataforma lista los negocios), `/customer/{customer_id}/card-link` (el enlace a la tarjeta, con la acción `send`), `/customer/{customer_id}/photo` y `/user/photo` (las fotos), `/card/{token}/google-wallet` y `/public/logo/{business_id}.png` (los activos que cargan el pase y el correo); `tests/rules/test_routes.py` los permite con `SUB_RESOURCES`, y un activo público puede llevar su formato en la URL (`ASSET_SUFFIXES`). Sus nombres con guion vienen del contrato del frontend.

```mermaid
flowchart LR
    ROOT["/api/v1"] --> AUTH["/auth"]
    ROOT --> BUS["/business"]
    ROOT --> USER["/user"]
    ROOT --> TIER["/tier"]
    ROOT --> CUST["/customer"]
    ROOT --> CHK["/checkout"]
    ROOT --> MOV["/movement"]
    ROOT --> PLAT["/platform"]
    ROOT --> CARD["/card (público)"]

    AUTH --> L["POST /login"]
    AUTH --> LO["POST /logout"]
    AUTH --> ME["GET /me"]

    BUS --> BU["PATCH /update"]

    USER --> UL["GET /list"]
    USER --> UC["POST /create"]
    USER --> UG["GET /{user_id}"]
    USER --> UU["PATCH /{user_id}/update"]

    TIER --> TL["GET /list"]
    TIER --> TU["PATCH /{tier_id}/update"]

    CUST --> CL["GET /list"]
    CUST --> CS["GET /summary"]
    CUST --> CK["GET /lookup"]
    CUST --> CC["POST /create"]
    CUST --> CG["GET /{customer_id}"]
    CUST --> CU["PATCH /{customer_id}/update"]
    CUST --> CX["POST /{customer_id}/cancel"]
    CUST --> CLK["POST /{customer_id}/card-link"]
    CUST --> CLS["POST /{customer_id}/card-link/send"]

    CHK --> KP["POST /preview"]
    CHK --> KC["POST /create"]
    CHK --> KG["GET /{checkout_id}"]

    MOV --> VL["GET /list"]
    MOV --> VE["GET /export"]

    PLAT --> PB["GET /business/list"]
    PLAT --> PS["GET /business/summary"]
    PLAT --> PG["GET /business/{business_id}"]
    PLAT --> PU["PATCH /business/{business_id}/update"]

    CARD --> DG["GET /{token}"]
    CARD --> DW["GET /{token}/google-wallet"]
```

## 5. Inicio y cierre de sesión

### Login

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant FE as Frontend
    participant API as auth_api.login
    participant TS as services/turnstile_service
    participant CF as Cloudflare siteverify
    participant SVC as services/auth_service
    participant SEC as core/security
    participant DB as PostgreSQL

    U->>FE: email + contraseña (+ widget Turnstile)
    FE->>API: POST /api/v1/auth/login (form: username, password; header X-Turnstile-Token)
    API->>TS: verify_turnstile(token)
    opt TURNSTILE_ENABLED
        TS->>CF: POST secret + response (sin remoteip, timeout 5 s)
        CF-->>TS: success, hostname, error-codes
    end
    alt token ausente, inválido o Cloudflare sin responder
        API-->>FE: 400 turnstile_failed (no toca login_attempts)
    end
    API->>SVC: login_retry_after(email)
    SVC->>DB: SELECT login_attempts
    alt email bloqueado (5 fallos)
        API-->>FE: 429 Too many failed login attempts + Retry-After
    end
    API->>DB: SELECT user WHERE email = ?
    API->>SEC: verify_password(password, hashed_password)
    alt credenciales incorrectas
        API->>SVC: register_failed_login(email)
        SVC->>DB: failed_count + 1 (bloquea al llegar a 5)
        API-->>FE: 401 Incorrect email or password
    else contraseña correcta
        API->>SVC: clear_failed_logins(email)
        alt usuario inactivo
            API-->>FE: 403 Inactive user
        else su negocio está suspendido
            API-->>FE: 403 Business suspended
        else correcto
            API->>SEC: create_access_token(user_id, role, business_id) + jti único
            SEC-->>API: JWT (HS256, expira en 480 min)
            API-->>FE: 200 {access_token} + Set-Cookie access_token (httpOnly)
        end
    end
```

### Turnstile en el login

Cloudflare Turnstile frena bots en el login (wiki: *Servicios de terceros: Turnstile en el login y respaldos en B2*). Lo hace `services/turnstile_service.py` y lo llama `auth_api.login` **antes** del bloqueo H4.

| `TURNSTILE_ENABLED` | Comportamiento |
|---|---|
| `false` (desarrollo, CI, demo sin internet) | La cabecera se ignora y no se llama a Cloudflare: el login funciona igual que antes |
| `true` (producción) | Un `POST` a `siteverify` con `TURNSTILE_SECRET` y el token, con 5 s de plazo. Pasa solo si Cloudflare responde `success: true` **y** el `hostname` es el de `FRONTEND_PUBLIC_URL`. Todo lo demás (sin token, token inválido, timeout, error de red, respuesta rara) es 400 `turnstile_failed`: *fail-closed* |

- **Orden: Turnstile → bloqueo H4 → credenciales.** Un bot que no pasa Turnstile nunca suma a `login_attempts`, así que no puede bloquear el email de un usuario real.
- **Sin `remoteip`.** El entrypoint confía en cualquier `X-Forwarded-For` (`--forwarded-allow-ips '*'`), así que la IP del cliente no es confiable detrás de Cloudflare y Coolify; `siteverify` funciona sin ella.
- Se registran los `error-codes` de Cloudflare en el log, nunca el secreto.
- Es una cabecera y no un campo del formulario porque el endpoint es `def` síncrono con `OAuth2PasswordRequestForm`: leer otro campo pediría `await request.form()`, que prohíbe `tests/rules/test_sync.py`.

### Límite de intentos (H4)

```mermaid
stateDiagram-v2
    [*] --> Libre
    Libre --> Contando: login fallido
    Contando --> Contando: fallo 2 a 4 (401)
    Contando --> Libre: login correcto (se borra el contador)
    Contando --> Libre: pasan 15 min sin fallos
    Contando --> Bloqueado: fallo 5 (401)
    Bloqueado --> Bloqueado: cualquier intento (429)
    Bloqueado --> Libre: pasan 15 min
```

- Es por email, en minúscula, y cuenta igual para emails que no existen, así que no revela cuáles existen.
- Durante el bloqueo, ni la contraseña correcta entra; si no, el bloqueo no frenaría un ataque.
- Configurable con `LOGIN_MAX_ATTEMPTS` (5) y `LOGIN_LOCKOUT_MINUTES` (15).
- Contra: alguien que conozca un email puede bloquearlo 15 minutos a propósito. En producción lo mitiga Turnstile, que va antes del contador. Se acepta para el MVP; la alternativa (contar por IP) no es confiable detrás del proxy de Cloudflare y Coolify.

### Logout (H2)

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente (frontend, lector o Swagger)
    participant API as auth_api.logout
    participant SVC as services/auth_service
    participant DB as PostgreSQL

    C->>API: POST /api/v1/auth/logout (cookie o Bearer)
    alt token válido
        API->>SVC: revoke_token(jti, exp)
        SVC->>DB: DELETE revoked_tokens expirados
        SVC->>DB: INSERT revoked_tokens (jti, expires_at)
    else sin token, inválido o vencido
        Note over API: nada que revocar
    end
    API-->>C: 204 + borra la cookie
    C->>API: GET /api/v1/auth/me con el mismo token
    API->>DB: ¿jti en revoked_tokens?
    API-->>C: 401
```

Un JWT no se puede "borrar": sigue siendo válido hasta su `exp`. Por eso cada token lleva un `jti` único y el logout lo guarda en `revoked_tokens`. Solo se cierra **esa** sesión; si el usuario entró desde otro equipo, esa otra sesión sigue abierta. Los tokens emitidos antes de este cambio no tienen `jti` y se rechazan: hay que volver a iniciar sesión una vez.

**Cambio de contraseña.** Cerrar todas las sesiones de un usuario no cabe en `revoked_tokens`, que guarda un `jti` por token. Por eso cada token lleva `iat` (hora de emisión, con fracción de segundo) y `users.password_changed_at` guarda el último cambio. `PATCH /user/{user_id}/update` con `password` lo actualiza, y `get_current_user` responde 401 a todo token emitido antes (`core/security.py`, `token_predates_password_change`). Un token sin `iat`, anterior a esta regla, solo vale mientras la contraseña no haya cambiado. Si el admin cambia **su propia** contraseña, la misma respuesta le renueva la cookie (`start_session`) para que no lo saque del panel; sus otras sesiones sí se cierran.

Cualquier usuario cambia la suya con `POST /user/password/update` (`profile_api.py`, sin id en la ruta). Pide la contraseña actual, para que una sesión abierta en la caja no baste para quedarse con la cuenta; los fallos usan el mismo contador por email que el login (H4). Hash y fecha del cambio salen de `auth_service.set_password`, que también usa `/user/{user_id}/update`.

## 6. Petición autenticada y aislamiento entre negocios

Toda ruta protegida pasa por las dependencias de `api/v1/dependencies.py`. Si el recurso pertenece a otro negocio se responde **404**, igual que si no existiera, para no revelar que existe.

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente HTTP
    participant DEP as dependencies.py
    participant R as user_api
    participant DB as PostgreSQL

    C->>DEP: GET /api/v1/user/7 (cookie o Bearer)
    DEP->>DEP: get_token_data: decodifica el JWT
    DEP->>DB: ¿jti en revoked_tokens?
    alt sin token, token inválido o revocado
        DEP-->>C: 401
    end
    DEP->>DB: get_current_user: SELECT user por id
    alt token emitido antes de password_changed_at
        DEP-->>C: 401
    end
    DEP->>DB: get_current_active_user: is_active y estado del negocio
    alt usuario inactivo o negocio suspendido
        DEP-->>C: 403
    end
    DEP->>DEP: require_permission(users.manage)
    alt rol sin permiso
        DEP-->>C: 403 Permission denied
    end
    DEP->>DB: get_business_id: SET LOCAL ROLE memberplus_tenant y app.business_id
    DEP->>R: get_user(user_id=7, business_id)
    R->>DB: SELECT user 7
    alt no existe o es de otro negocio
        R-->>C: 404 User not found
    else mismo negocio
        R-->>C: 200 UserResponse
    end
```

### Cadena de dependencias

```mermaid
flowchart LR
    RT["get_request_token<br/>cookie o Bearer"] --> T
    T["get_token_data<br/>JWT → TokenData<br/>401 si el jti está revocado"] --> CU["get_current_user<br/>User desde la BD<br/>401 si el token es anterior<br/>al cambio de contraseña"]
    CU --> CA["get_current_active_user<br/>= CurrentUser<br/>ensure_user_can_access:<br/>403 si inactivo o negocio suspendido"]
    CA --> RR["require_permission(...)<br/>403 si el rol no tiene el permiso"]
    CA --> BI["get_business_id<br/>= BusinessId<br/>activa RLS en la sesión"]
    SD["get_session<br/>= SessionDep"] --> CU
    SD --> CA
    SD --> T
    LOGIN["auth_api.login"] -. "misma regla" .-> CA
```

### Row Level Security (defensa en profundidad)

El filtro por `business_id` en cada consulta es la primera barrera. La segunda es PostgreSQL: aunque una consulta olvide el filtro, la base no devuelve ni acepta filas de otro negocio (`db/rls.py`, migración `e4a7b9c1d3f5`, issue #74).

- La migración crea el rol `memberplus_tenant` (sin login y sin `BYPASSRLS`) y una política `tenant_isolation` en cada tabla de negocio: `businesses` compara `id`; `users`, `tiers`, `customers`, `purchases`, `card_deliveries`, `card_emails` y `membership_payments` comparan `business_id`, contra el ajuste `app.business_id`. La política vale para leer (`USING`) y para escribir (`WITH CHECK`): mover o crear una fila en otro negocio también falla.
- `get_business_id` llama a `rls.activate(session, business_id)`: la transacción en curso y cada una que empiece después (evento `after_begin`) corren con `SET LOCAL ROLE memberplus_tenant` y `app.business_id` del token. `SET LOCAL` muere con la transacción, así que una conexión del pool nunca lleva el negocio a otra petición.
- Lo que no pasa por `BusinessId` sigue con el usuario de la conexión, dueño de las tablas (superusuario en Docker y Coolify), que no está sujeto a RLS: login, `/auth/me`, la tarjeta pública, `/public/logo`, el panel de plataforma, el seed y Alembic. Necesitan filas de varios negocios a propósito.
- Con el rol y sin `app.business_id`, la política no deja ver ninguna fila (*fail closed*).
- Las llaves foráneas no se ven afectadas: PostgreSQL las verifica sin RLS.
- SQLite no tiene RLS: ahí `activate()` solo anota el negocio y el aislamiento lo da la aplicación.
- Una tabla nueva con `business_id` va en `rls.TABLES` y su política en una migración nueva; `tests/rules/test_rls.py` falla si falta.

## 7. Arranque de la aplicación

```mermaid
flowchart TB
    MIG["alembic upgrade head<br/>(antes de arrancar)"] -.-> START
    START["uvicorn main:app"] --> CFG["core/config.py<br/>Settings lee .env"]
    CFG --> ENG["db/database.py<br/>crea engine (Postgres o SQLite)"]
    ENG --> APP["create_app()"]
    APP --> CORS["setup_cors(app)"]
    APP --> ROUT["include_router por cada API_V1_ROUTERS<br/>con prefijo /api/v1"]
    APP --> LS["lifespan: check_database_connection()<br/>SELECT 1"]
    LS --> READY["API lista en :8000"]
```

La app **no crea tablas**: el esquema lo maneja Alembic. Detalle en [MIGRATIONS.md](MIGRATIONS.md).

## 8. Cómo agregar un módulo nuevo

```mermaid
flowchart LR
    A["1. models/x_model.py<br/>tabla con business_id"] --> B["2. models/__init__.py<br/>importar el modelo"]
    B --> C["3. schemas/x_schema.py<br/>XCreate · XUpdate · XResponse"]
    C --> D["4. api/v1/x_api.py<br/>router /x con BusinessId"]
    D --> E["5. main.py<br/>agregar a API_V1_ROUTERS"]
    E --> MG["6. alembic revision --autogenerate<br/>y alembic upgrade head"]
    MG --> F["7. tests/<br/>incluye prueba de aislamiento"]
```

Reglas para todos los módulos:

- Toda tabla de datos de negocio lleva `business_id` y toda consulta filtra por `BusinessId`.
- `business_id` nunca aparece en un schema de entrada (`XCreate`, `XUpdate`).
- Un recurso de otro negocio responde 404.
- Los schemas de salida nunca exponen campos sensibles (`hashed_password`, tokens).
- Los nombres de personas (clientes incluidos) usan `PersonName`.
- Todo `Enum` de un modelo se declara con `sa_type=sa.Enum(X, name="x", values_callable=enum_values)` para guardarse en minúscula.
