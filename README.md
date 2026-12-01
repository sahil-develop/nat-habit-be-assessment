# TaskFlow [LAST UPDATE 1 dec 2026]

Small task management API with projects, tasks, Redis caching, and background notifications.

## Stack

FastAPI, PostgreSQL, SQLAlchemy, Alembic, Redis, Celery, JWT, Pytest, Docker.

## Run

```bash
docker compose up --build
```

API: `http://localhost:8000`

Swagger: `http://localhost:8000/docs`

Migrations run on startup.

## Environment

Copy `.env.example` and set:

* `DATABASE_URL`
* `REDIS_URL`
* `CELERY_BROKER_URL`
* `CELERY_RESULT_BACKEND`
* `JWT_SECRET_KEY`
* `JWT_ALGORITHM`
* `ACCESS_TOKEN_EXPIRE_MINUTES`
* `CORS_ORIGINS`

## Architecture

```text
FastAPI → PostgreSQL
FastAPI → Redis → GET /tasks cache
FastAPI → Celery → Worker → PostgreSQL
Celery Beat → Worker → overdue notifications
```

Task list results are cached in Redis. Task changes clear the user's task cache to avoid stale results.

## Tests

To run tests on the host machine (pointing to containerized Postgres/Redis):

```bash
DATABASE_URL=postgresql+asyncpg://taskflow:taskflow@localhost:5433/taskflow_test \
REDIS_URL=redis://localhost:6380/2 \
CELERY_BROKER_URL=redis://localhost:6380/2 \
CELERY_RESULT_BACKEND=redis://localhost:6380/3 \
.venv/bin/pytest
```

Tests use PostgreSQL and Redis.

## Deployment

The project is not deployed. It can be run with Docker Compose on a server, with managed PostgreSQL and Redis if needed.

## Tradeoffs

* Projects have a single owner; there is no team/membership system.
* Unauthorized project/task access returns `404`.
* Celery uses a synchronous database session.
* Task cache is cleared per user instead of invalidating individual pages.

## With More Time

* Project members
* Refresh tokens
* Idempotency for task creation
# nat-habit-be-assessment
