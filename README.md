# Produktionscharge DDD Microservice

A Python FastAPI microservice implementing Domain-Driven Design principles for managing production batch lifecycles.

## Quick Start

```bash
# Install dependencies
poetry install

# Run tests
poetry run pytest

# Start development server
poetry run uvicorn src.main:app --reload
```

## Architecture

Clean Architecture implementation with:
- **Domain Layer**: Business entities, value objects, and domain services
- **Application Layer**: Use cases and application interfaces
- **Infrastructure Layer**: Database repositories, API controllers, external services

## Technology Stack

- Python 3.12+
- FastAPI
- SQLAlchemy with SQLite
- pytest + pytest-mock
- Docker