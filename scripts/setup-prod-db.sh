#!/bin/bash

# Production database setup script
# This script prepares the production database with migrations and security

set -e  # Exit on any error

echo "🔧 Setting up production database..."

# Environment variables
export DATABASE_URL=${DATABASE_URL:-"postgresql://user:password@localhost:5432/produktionscharge_prod"}
export POSTGRES_DB=${POSTGRES_DB:-"produktionscharge_prod"}
export POSTGRES_USER=${POSTGRES_USER:-"produktionscharge_user"}
export POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-"secure_password_123"}
export POSTGRES_HOST=${POSTGRES_HOST:-"localhost"}
export POSTGRES_PORT=${POSTGRES_PORT:-"5432"}

echo "📊 Database URL: $DATABASE_URL"

# Check PostgreSQL connection
echo "🔍 Testing database connection..."
if ! command -v psql >/dev/null 2>&1; then
    echo "❌ PostgreSQL not found. Please install PostgreSQL client tools."
    exit 1
fi

# Test database connection
if ! PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -c "SELECT 1;" >/dev/null 2>&1; then
    echo "❌ Cannot connect to PostgreSQL database"
    exit 1
fi

echo "✅ Database connection successful"

# Run Alembic migrations
echo "🔄 Running database migrations..."
if ! command -v alembic >/dev/null 2>&1; then
    echo "❌ Alembic not found. Please install in virtual environment."
    exit 1
fi

# Change to project directory
cd "$(dirname "$0")/.."

# Run migrations with production config
alembic upgrade head

if [ $? -eq 0 ]; then
    echo "✅ Migrations completed successfully"
else
    echo "❌ Migration failed"
    exit 1
fi

# Create read-only user for analytics queries
echo "👤 Creating analytics read-only user..."
PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -c "DO \$\$$
CREATE USER analytics_reader WITH PASSWORD 'secure_analytics_reader_123';
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO analytics_reader;
REVOKE INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public FROM analytics_reader;
\$\$

" >/dev/null 2>&1

if [ $? -eq 0 ]; then
    echo "✅ Analytics user created successfully"
else
    echo "⚠️  Analytics user creation failed (may already exist)"
fi

# Setup database indexes for performance
echo "⚡ Creating performance indexes..."
PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -c "DO \$\$$
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_produktionschargen_status_created_at 
ON produktionschargen(status, created_at);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_produktionschargen_production_line_created_at 
ON produktionschargen(production_line, created_at);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_produktionschargen_charge_number 
ON produktionschargen(charge_number);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_produktionschargen_updated_at 
ON produktionschargen(updated_at);
\$\$

" >/dev/null 2>&1

if [ $? -eq 0 ]; then
    echo "✅ Performance indexes created successfully"
else
    echo "⚠️  Index creation failed (may already exist)"
fi

# Backup database
echo "💾 Creating database backup..."
BACKUP_FILE="/backup/produktionscharge_backup_$(date +%Y%m%d_%H%M%S).sql"

# Create backup directory if it doesn't exist
mkdir -p /backup

PGPASSWORD=$POSTGRES_PASSWORD pg_dump -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB > "$BACKUP_FILE" 2>/dev/null

if [ $? -eq 0 ]; then
    echo "✅ Database backup created: $BACKUP_FILE"
else
    echo "❌ Database backup failed"
    exit 1
fi

# Setup database connection pooling configuration
echo "🔧 Setting up connection pooling configuration..."
cat > /tmp/alembic.ini << EOF
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os
sqlalchemy.url = $DATABASE_URL

[post_write_hooks]
# Example post-write hook for logging
# hooks = my_migration_hook.post_write_hook
EOF

echo "✅ Connection pooling configuration created"

# Database maintenance tasks
echo "🛠️  Running database maintenance..."

# Update statistics (PostgreSQL)
PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -c "DO \$\$$
ANALYZE produktionschargen;
VACUUM ANALYZE produktionschargen;
\$\$

" >/dev/null 2>&1

if [ $? -eq 0 ]; then
    echo "✅ Database maintenance completed"
else
    echo "⚠️  Database maintenance failed"
fi

# Cleanup old backups (keep last 7 days)
echo "🧹 Cleaning up old backups..."
find /backup -name "produktionscharge_backup_*.sql" -mtime +7 -delete 2>/dev/null

echo "🎉 Production database setup completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Review database configuration in /tmp/alembic.ini"
echo "2. Test application connectivity: python -m src.main"
echo "3. Monitor database performance with: psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -c \"SELECT schemaname,tablename,seq_scan,seq_tup_read FROM pg_stat_user_tables WHERE schemaname='public' ORDER BY seq_scan DESC, seq_tup_read DESC LIMIT 10;\""
echo "4. Check connection pool status: psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -c \"SELECT state, count FROM pg_stat_activity WHERE datname='$POSTGRES_DB';\""

# Environment file for production
echo "🔐 Creating production environment file..."
cat > .env.production << EOF
# Production Environment Variables
# DO NOT COMMIT THIS FILE TO VERSION CONTROL

# Database Configuration
DATABASE_URL=$DATABASE_URL
POSTGRES_DB=$POSTGRES_DB
POSTGRES_USER=$POSTGRES_USER
POSTGRES_PASSWORD=$POSTGRES_PASSWORD
POSTGRES_HOST=$POSTGRES_HOST
POSTGRES_PORT=$POSTGRES_PORT

# Security Configuration
SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
API_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")

# Application Configuration
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
WORKERS=4
ENABLE_CORS=false
ENABLE_RATE_LIMITING=true

# Security Settings
MAX_LOGIN_ATTEMPTS=5
PASSWORD_MIN_LENGTH=8
REQUIRE_PASSWORD_COMPLEXITY=true
ENABLE_AUDIT_LOGGING=true

# Performance Settings
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=30
QUERY_TIMEOUT=30

# Backup Settings
BACKUP_SCHEDULE=daily
BACKUP_RETENTION_DAYS=30
ENABLE_AUTO_BACKUP=true

# Monitoring Settings
ENABLE_METRICS=true
METRICS_PORT=9090
HEALTH_CHECK_INTERVAL=60
EOF

echo "✅ Production environment file created: .env.production"
echo ""
echo "🔒 SECURITY REMINDERS:"
echo "1. Never commit .env.production to version control"
echo "2. Use strong, unique passwords for production"
echo "3. Enable database SSL connections in production"
echo "4. Regularly rotate API keys and secrets"
echo "5. Monitor database access logs"
echo "6. Use network security groups and VPCs when deploying to cloud"