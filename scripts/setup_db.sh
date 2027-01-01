#!/bin/bash
set -e

echo "Starting Tier 1 setup..."
echo "Starting PostgreSQL with Docker Compose..."
docker-compose -f KBOT/backend/docker-compose.yml up -d postgres --project-directory KBOT/backend

echo "Waiting for PostgreSQL to be ready..."
sleep 5

echo "Copying environment file..."
cp -n .env.local .env 2>/dev/null || true

echo "Running database migrations..."
export FLASK_APP=main.py
export DATABASE_URL=postgresql://postgres:password@localhost:5432/kbot
flask db init 2>/dev/null || true
flask db migrate -m "initial"
flask db upgrade

echo "Database setup complete."

if [ "$TIER" != "1" ]; then
    echo "Skipping ICP-related setup for Tier 1"
    exit 0
fi
