# Produktionscharge System Documentation

Welcome to the comprehensive documentation for the Produktionscharge (Production Batch) Management System.

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [API Documentation](#api-documentation)
4. [Domain Model](#domain-model)
5. [Development Guide](#development-guide)
6. [Deployment](#deployment)
7. [Troubleshooting](#troubleshooting)

## Overview

The Produktionscharge system is a Domain-Driven Design (DDD) application built with Python 3.12+, FastAPI, and SQLAlchemy. It manages production batches through their complete lifecycle, from creation to completion, with comprehensive tracking and quality control.

### Key Features

- **Production Batch Management**: Create, release, lock, and complete production batches
- **Quality Control**: Integrated quality inspection workflows
- **Real-time Monitoring**: WebSocket-based dashboard updates
- **Analytics**: Production trends and performance metrics
- **Audit Trail**: Complete audit logging for compliance

## Architecture

This system follows Clean Architecture principles with clear separation of concerns:

```
src/
├── domain/           # Business logic and entities
├── application/      # Use cases and application services
├── infrastructure/   # External concerns (database, API)
├── presentation/     # Read models and API endpoints
└── main.py          # Application entry point
```

### Domain Layer

Contains the core business logic:

- **Entities**: `Produktionscharge` (Production Batch)
- **Value Objects**: `ChargeStatus`, `ChargeNumber`, `QualityInspectionResult`
- **Services**: `ChargeNumberGenerator`, `ChargeStatusTransitionService`
- **Events**: Domain events for state changes

### Application Layer

Implements use cases and application services:

- **Use Cases**: `CreateProductionBatch`, `ReleaseProductionBatch`, `LockProductionBatch`, `CompleteProductionBatch`
- **Interfaces**: Repository and event publisher abstractions
- **Validation**: Business rule validation

### Infrastructure Layer

Handles external concerns:

- **Database**: SQLAlchemy ORM with SQLite
- **API**: FastAPI REST endpoints
- **Repositories**: Concrete repository implementations
- **Logging**: Structured logging configuration

### Presentation Layer

Manages API responses and read models:

- **API Routes**: REST endpoints for all operations
- **Read Models**: Analytics and monitoring data
- **WebSocket**: Real-time dashboard updates

## API Documentation

### Base URL
```
http://localhost:8000/api/v1
```

### Endpoints

#### Production Batches

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/production-batches` | Create new production batch |
| POST | `/production-batches/{id}/release` | Release production batch |
| POST | `/production-batches/{id}/lock` | Lock production batch |
| POST | `/production-batches/{id}/complete` | Complete production batch |
| GET | `/production-batches/{id}` | Get production batch details |

#### Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/analytics/production-trends` | Get production trends analytics |
| GET | `/analytics/real-time-monitoring` | Get real-time monitoring data |

### Request/Response Models

#### Create Production Batch
```json
{
  "charge_number": "CH-2024-001",
  "product_name": "Product A",
  "quantity": 1000,
  "production_line": "Line 1"
}
```

#### Release Production Batch
```json
{
  "released_by": "production_manager_001"
}
```

#### Lock Production Batch
```json
{
  "locked_by": "supervisor_001",
  "lock_reason": "Quality issue detected"
}
```

#### Complete Production Batch
```json
{
  "completed_by": "production_manager_001",
  "completion_notes": "Production completed successfully",
  "archive_location": "Warehouse A",
  "archive_date": "2024-01-15T10:00:00Z"
}
```

## Domain Model

### Charge Status

The production batch follows this state machine:

```
ERSTELLT (Created)
    ↓
FREIGEGEBEN (Released)
    ↓
GEPRÜFT (Inspected)
    ↓
ABGESCHLOSSEN (Completed)
    ↘
    GESPERRT (Locked) [from any state except completed]
```

### Business Rules

1. **Creation**: Batches start in `ERSTELLT` status
2. **Release**: Only batches in `ERSTELLT` status can be released
3. **Locking**: Batches can be locked from any status except `ABGESCHLOSSEN`
4. **Inspection**: Only released batches can be inspected
5. **Completion**: Only inspected batches can be completed
6. **Audit Trail**: All state changes are logged for compliance

## Development Guide

### Prerequisites

- Python 3.12+
- Poetry (dependency management)
- SQLite (database)

### Setup

1. Clone the repository
2. Install dependencies: `poetry install`
3. Set up environment: `cp .env.example .env`
4. Run database migrations: `alembic upgrade head`
5. Start the application: `poetry run python src/main.py`

### Testing

Run tests with pytest:
```bash
poetry run pytest
```

Test coverage:
```bash
poetry run pytest --cov=src
```

### Code Quality

Linting:
```bash
poetry run ruff check .
```

Formatting:
```bash
poetry run ruff format .
```

## Deployment

### Docker

Build the image:
```bash
docker build -t produktionscharge .
```

Run with Docker Compose:
```bash
docker-compose up -d
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Database connection string | `sqlite:///produktionscharge.db` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `API_HOST` | API server host | `0.0.0.0` |
| `API_PORT` | API server port | `8000` |

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Ensure database file exists
   - Check DATABASE_URL environment variable

2. **Import Errors**
   - Run `poetry install` to install dependencies
   - Check PYTHONPATH includes src directory

3. **Test Failures**
   - Ensure test database is clean
   - Run migrations before tests

### Logging

Check logs for detailed error information:
- Application logs: `logs/application.log`
- Audit logs: `logs/audit.log`
- Batch operations: `logs/batch_operations.log`

### Performance

For production deployment:
- Use PostgreSQL instead of SQLite
- Configure connection pooling
- Enable query optimization
- Monitor memory usage

## Support

For technical support or questions:
- Check the troubleshooting section
- Review the test cases for usage examples
- Consult the domain model documentation