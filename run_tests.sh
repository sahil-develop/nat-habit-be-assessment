#!/bin/bash
DATABASE_URL=postgresql+asyncpg://taskflow:taskflow@localhost:5433/taskflow_test \
REDIS_URL=redis://localhost:6380/2 \
CELERY_BROKER_URL=redis://localhost:6380/2 \
CELERY_RESULT_BACKEND=redis://localhost:6380/3 \
.venv/bin/pytest "$@"
