#!/bin/bash
# Simplified Docker entrypoint script with fallback
set -e

echo "🐳 Starting Produktionscharge container..."

# Create data directory
mkdir -p /app/data

# Try to run migrations
echo "🔄 Running database migrations..."
cd /app || exit 1
if python scripts/migrate.py; then
    echo "✅ Migrations completed"
else
    echo "⚠️ Migration failed, continuing anyway..."
fi

# Start the application
echo "🚀 Starting application..."
exec uvicorn src.main:app --host 0.0.0.0 --port 8000