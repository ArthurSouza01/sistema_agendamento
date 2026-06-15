# SGCE — Sistema de Gestão Clínica Estética

Sistema de agendamento para clínicas de estética com múltiplos profissionais, salas, procedimentos e integração com Google Calendar.

## Stack

- **Django 6.0** + PostgreSQL 16
- **HTMX** — interface dinâmica sem SPA
- **Celery + Redis** — tarefas assíncronas (Google Calendar, e-mails)
- **Docker Compose** — 5 serviços (web, celery, celery-beat, db, redis)
- **Gunicorn + Whitenoise** — produção

## Quick Start

```bash
# 1. Copiar e configurar ambiente
cp .env.example .env
# Edite .env com suas credenciais (SECRET_KEY, banco, e-mail, etc.)

# 2. Subir os serviços
docker compose up -d

# 3. Aplicar migrações
docker compose exec web python manage.py migrate

# 4. Criar superusuário
docker compose exec web python manage.py createsuperuser

# 5. Acessar
open http://localhost:8000
```

## Serviços

| Serviço | Porta | Função |
|---------|-------|--------|
| `web` | 8000 | Django + Gunicorn |
| `celery` | — | Worker de tarefas |
| `celery-beat` | — | Agendador (e-mail diário 08:00) |
| `db` | 5432 | PostgreSQL |
| `redis` | 6379 | Broker + Cache |

## Variáveis de Ambiente

Ver `.env.example` para todas as variáveis disponíveis.

## Desenvolvimento

Bind mount ativo — alterações no código são refletidas imediatamente
(sem rebuild). Para restartar após alterações no `.env` ou `docker-compose.yml`:

```bash
docker compose down && docker compose up -d
```

## Google Calendar

1. Criar service account no Google Cloud Console
2. Baixar JSON e salvar como `service-account.json` na raiz do projeto
3. Compartilhar calendário com o `client_email` da service account
4. Preencher `google_calendar_id` no profissional via admin Django
