# Aesthetics Clinic Management System

Python 3.12 / Django 6.0.6 / HTMX / Celery + Redis / PostgreSQL

## Quick Start (Docker)
```bash
docker compose up -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

Acessar em `http://localhost:8000`. Outros dispositivos na mesma rede usam o IP do host.

## Quick Start (local — sem Docker)
- Copiar `.env.example` para `.env` e ajustar
- Ativar venv: `source venv/bin/activate`
- Instalar: `pip install -r requirements.txt`
- Rodar: `python manage.py migrate && python manage.py runserver`
- Celery: `celery -A sgce worker -l INFO`

## Docker Stack
| Serviço | Imagem | Porta | Comando |
|---------|--------|-------|---------|
| `web` | build do Dockerfile | `8000` | `runserver 0.0.0.0:8000` |
| `celery` | build do Dockerfile | — | `celery -A sgce worker -l INFO` |
| `db` | `postgres:16-alpine` | `5432` | — |
| `redis` | `redis:7-alpine` | `6379` | — |

- **Dockerfile**: Python 3.12-slim, WORKDIR `/app`, `0.0.0.0:8000` (acesso rede local)
- **Arquivos estáticos**: bind mount `.:/app` → edição sem rebuild
- **`service-account.json`**: montado de `./venv/service-account.json → /app/service-account.json`
- **`.dockerignore`**: ignora `venv/`, `__pycache__`, `.git`, `.env`, `service-account*.json`, etc.
- `depends_on` com `condition: service_healthy` no PostgreSQL (healthcheck via `pg_isready`)

### Comandos úteis (Docker)
```bash
docker compose up -d           # subir tudo
docker compose down            # parar tudo
docker compose build           # rebuildar imagens
docker compose restart web     # restart sem rebuild (bind mounts)
docker compose logs celery     # logs do celery
docker compose exec web python manage.py shell
```

## Banco de Dados (PostgreSQL)
- Config via variáveis de ambiente (`.env`): `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
- Volume nomeado `pg_data` para persistência
- Healthcheck com `pg_isready -U sgce`

## Variáveis de Ambiente (`.env`)
```
DEBUG=True
SECRET_KEY=<chave-django>
ALLOWED_HOSTS=*

DB_ENGINE=django.db.backends.postgresql
DB_NAME=sgce
DB_USER=sgce
DB_PASSWORD=sgce
DB_HOST=db
DB_PORT=5432

CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

GOOGLE_SERVICE_ACCOUNT_JSON_PATH=service-account.json
```

Todas lidas via `python-decouple` (`config()`). O `.env` não é versionado (`.gitignore`).

## Dependências (requirements.txt)
- `Django==6.0.6`, `celery==5.4.0`, `redis==5.2.1`
- `psycopg[binary]==3.3.4` — driver PostgreSQL
- `python-decouple==3.8` — env vars
- `google-api-python-client==2.197.0`, `google-auth-httplib2==0.4.0` — Google Calendar API
- `python-dateutil`, `sqlparse`, `tzdata`, `kombu`

## Configurações (sgce/settings.py)
- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` via `config()`
- `DATABASES` via `DB_*` env vars (PostgreSQL)
- `CELERY_BROKER_URL` e `CELERY_RESULT_BACKEND` via `config()`
- `GOOGLE_SERVICE_ACCOUNT_JSON_PATH` via `config()`

## Django Commands
- `python manage.py makemigrations` + `python manage.py migrate`
- `python manage.py createsuperuser`
- `python manage.py shell`

## Locale & Timezone
- `LANGUAGE_CODE = 'pt-br'` — all user-facing text in pt-br
- `TIME_ZONE = 'America/Sao_Paulo'`
- `CELERY_TIMEZONE = 'America/Sao_Paulo'`
- `USE_TZ = True` — server datetimes in UTC, converted to America/Sao_Paulo on display

## Architecture (5 apps)

| App | Responsibility |
|-----|---------------|
| `customers` | Clients & clinical history |
| `professionals` | Practitioners, working hours, specialties, google_calendar_id |
| `procedures` | Procedure catalog, pricing, duration |
| `rooms` | Physical rooms, procedure compatibility |
| `appointments` | Orchestrator — booking, Celery triggers |

**Dependency rule:** `customers`, `professionals`, `procedures`, `rooms` must never import from `appointments`. Only `appointments` may import from all others.

## Business Rules (appointments)
- Overlap detection: `start_A < end_B AND end_A > start_B`
- Before save, validate: professional not busy, room not busy, room supports procedure, professional performs procedure, within working hours
- Use `transaction.atomic()` + `select_for_update()` to prevent race conditions
- Always use `django.utils.timezone` for datetime operations
- Multi-item booking: `AppointmentItemFormSet` (formset factory) in `create.html`; items ordered via `can_order=True`
- `validate_chain(items)` validates each item + cross-item conflicts (same prof/room overlap)
- `get_available_slots(professional, date, duration, exclude_ranges)` — 15-min slots, optionally excluding already-booked ranges
- Frontend auto-fills subsequent items' `start_time` based on previous item's `start_time + duration` (from `data-duration`)
- `validate_professional_performs_procedure(professional, procedure)` — checks M2M relationship

## Google Calendar Integration
- **Service Account** (NÃO OAuth Web Client): JSON key no formato `{"type": "service_account", "client_email": "...", ...}`
- Arquivo em `venv/service-account.json`, montado em `/app/service-account.json` no Docker
- **Compartilhar calendário**: adicionar o `client_email` da service account como colaborador do Google Agenda com permissão "Fazer alterações em eventos"
- `Professional.google_calendar_id`: campo no profissional com o email do calendário compartilhado (ex: `xxx@group.calendar.google.com`)
- Create/update/cancel → Celery task. Never call Google API in request cycle
- Tasks em `appointments.integrations.google_calendar`
- Retry com `autoretry_for` para timeouts e rate limits
- Tratamento de `HttpError` silencioso se API falhar
- Se `google_calendar_id` estiver vazio, a task retorna `None` sem erro

## Frontend
- Django Templates + HTMX (no SPA framework)
- Custom CSS in `static/css/styles.css` (no framework). Palette via CSS custom properties.
- HTMX endpoints: `/appointments/htmx/rooms-by-procedure/`, inline availability validation
- Multi-item formset in `create.html`; add via `/appointments/htmx/item-form/`
- Inline validation: `professionalProcedures` JSON map for professional→procedure check
- `.item-error` div per item for real-time validation messages (prof-proc, slot availability)
- `getExcludedRanges()` / `buildExcludeParam()` prevents subsequent items from showing slots occupied by earlier chain items
- Templates in `templates/` directory (base + `appointments/` subdir)
- Sidebar navigation in `base.html` — 5 apps + dashboard. Active state via `section` context variable.

## App Pages & URLs
| Page | URL | Context `section` |
|------|-----|-------------------|
| Dashboard | `/` | `dashboard` |
| Appointments | `/appointments/` | `appointments` |
| Customers | `/customers/` | `customers` |
| Professionals | `/professionals/` | `professionals` |
| Procedures | `/procedures/` | `procedures` |
| Rooms | `/rooms/` | `rooms` |

Each CRUD app shares the same pattern: list page (card + table), create/edit via modal, delete with confirmation modal. All user-facing text in pt-br.

## UI & Styling

### Color Palette
| Role | Color | CSS Variable |
|------|-------|-------------|
| Primary (brand/actions) | Emerald 600 `#059669` | `--primary` |
| Primary hover | Emerald 700 `#047857` | `--primary-hover` |
| Secondary (labels/borders) | Slate 500 `#64748b` | `--secondary` |
| Background | Slate 50 `#f8fafc` | `--bg` |
| Surface (cards/modals) | White `#ffffff` | `--surface` |
| Text | Slate 800 `#1e293b` | `--text` |
| Danger (errors) | Rose 600 `#e11d48` | `--danger` |

### Typography & Layout
- Font: `Inter`, `Geist`, or `system-ui` sans-serif
- Input/button radius: 8px (`border-radius: var(--radius)`)
- Focus ring: `3px solid var(--primary-glow)` (emerald at 20% opacity)
- Table cells: 12px/16px padding, `#e2e8f0` dividers
- Cards: white surface + `box-shadow: var(--shadow)`

### HTMX Dynamic Patterns
- **Loading:** `htmx-indicator` class shows a CSS spinner on in-flight requests
- **Progress bar:** thin emerald bar at top of viewport during requests
- **Inline validation:** field change triggers availability check; errors render in `.validation-error` (rose bg/red text)
- **Modals:** forms loaded dynamically into `.modal-overlay` with `backdrop-filter: blur(4px)`

## Coding Standards
- Type hints on all services, tasks, utility functions
- Docstrings on date/time overlap validation
- Django form `clean_*` / `clean()` for validation
- Celery tasks: always `autoretry_for` transient failures
- All FK fields must use explicit `related_name`
- All models must implement `__str__`
