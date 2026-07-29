# CAIS System

CAIS system for user and report management for the CAIS institute.

## Useful Commands

### Local Environment

1. Sync dependencies:

```bash
uv sync
```

2. Activate the virtual environment:

```bash
source .venv/bin/activate
```

3. Run the application:

```bash
uvicorn app.main:app --reload
```

---

### Docker

Run only the PostgreSQL database:

```bash
docker compose up -d db
```

Run both the application and the database:

```bash
docker compose up --build
```

Stop all services:

```bash
docker compose down
```

---

## Bootstrap: create the first admin user

The system is invite-only, so the first ADM/RH user must be seeded directly.
Use the `create_admin` script (idempotent — safe to re-run):

```bash
# with the stack running (runs inside the backend container):
docker compose exec backend python -m app.scripts.create_admin \
    --cpf 11144477735 --password senha123 \
    --email admin@exemplo.com --full-name "Admin"

# locally (venv), with .env pointing DATABASE_URL to the DB:
uv run python -m app.scripts.create_admin --cpf 12345678900 --password senha123
```

Then log in with `username=<cpf>` and the chosen password. Args also accept the
`ADMIN_CPF`/`ADMIN_EMAIL`/`ADMIN_PASSWORD`/`ADMIN_NAME` env vars as fallback.

---

## Database Migrations with Alembic

This project uses Alembic for database version control and schema migrations.

### Standard Migration Workflow

1. Generate a new automatic migration after changing your models:

```bash
uv run alembic revision --autogenerate -m "describe_your_changes"
```

2. Apply all pending migrations to the database:

```bash
uv run alembic upgrade head
```

### Create a Manual Migration

Use this when you need custom SQL scripts, data population, or advanced database operations:

```bash
uv run alembic revision -m "manual_migration_name"
```

### Rollback the Last Migration

Undo the most recent migration:

```bash
uv run alembic downgrade -1
```

### Check Current Migration Version

Show the current migration applied to the database:

```bash
uv run alembic current
```

### View Migration History

List all generated migrations:

```bash
uv run alembic history
```

---

