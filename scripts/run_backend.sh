#!/bin/bash
set -e

echo "Starting KBOT backend in development mode..."

if [ "$TIER" == "1" ]; then
    echo "Running Tier 1 backend services..."
    # Skip ICP-related services
fi

# Ensure environment file exists
cp -n .env.local .env 2>/dev/null || true

# Set up API keys from Windows files
if [ -f scripts/setup_keys.sh ]; then
    chmod +x scripts/setup_keys.sh
    ./scripts/setup_keys.sh
else
    echo "Warning: scripts/setup_keys.sh not found. API keys may be missing."
fi

# Ensure database is running
docker-compose -f KBOT/backend/docker-compose.yml up -d postgres --project-directory KBOT/backend

export FLASK_APP=KBOT/backend/main.py
export FLASK_ENV=development
python3 -m flask run --host=0.0.0.0 --port=5000
