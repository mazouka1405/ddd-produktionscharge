#!/bin/bash
# Docker entrypoint script

set -e

# Function to wait for database
wait_for_db() {
    echo "⏳ Waiting for database..."
    # For SQLite, we just need to ensure the directory exists
    mkdir -p /app/data
    echo "✅ Database ready"
}

# Function to run migrations
run_migrations() {
    echo "🔄 Running database migrations..."
    cd /app
    python scripts/migrate.py
    echo "✅ Migrations completed"
}

# Function to start the application
start_app() {
    echo "🚀 Starting application..."
    exec uvicorn src.main:app --host 0.0.0.0 --port 8000
}

# Main execution
main() {
    echo "🐳 Starting Produktionscharge container..."
    
    # Wait for database (if needed)
    wait_for_db
    
    # Run migrations
    run_migrations
    
    # Start the application
    start_app
}

# Run main function
main "$@"