# Use Python 3.12 slim image
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    dos2unix \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Poetry
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && poetry config virtualenvs.create false && poetry install --no-root --only main

# Copy application code
COPY src/ ./src/
COPY alembic.ini ./
COPY src/infrastructure/database/migrations/ ./migrations/
COPY scripts/ ./scripts/
COPY ui/ ./ui/
COPY docker-entrypoint.sh ./
COPY docker-entrypoint-simple.sh ./

# Fix entrypoint script permissions and line endings
RUN dos2unix docker-entrypoint.sh docker-entrypoint-simple.sh && \
    chmod +x docker-entrypoint.sh docker-entrypoint-simple.sh

# Create data directory
RUN mkdir -p /app/data

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=5 \
    CMD curl -f http://localhost:8000/health || exit 1

# Use primary entrypoint script with fallback
ENTRYPOINT ["./docker-entrypoint.sh"]
# Fallback command in case entrypoint fails
CMD ["./docker-entrypoint-simple.sh"]