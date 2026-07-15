#!/bin/bash
set -e

echo "Running database migrations..."
alembic upgrade head

echo "Seeding initial data..."
python -m scripts.seed || echo "Seed completed or already seeded"

echo "Starting API server..."
exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 4
