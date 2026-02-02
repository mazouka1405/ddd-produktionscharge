# Quickstart Guide: Produktionscharge Aggregate

**Feature**: 001-produktionscharge  
**Date**: 2026-01-22  
**Purpose**: Quick setup and development guide

## Prerequisites

- Python 3.12+
- Docker and Docker Compose
- Git
- VS Code (recommended) with Python extensions

## Development Setup

### 1. Clone and Setup

```bash
git clone <repository-url>
cd my-ddd-project
git checkout 001-produktionscharge
```

### 2. Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Database Setup

```bash
# Initialize database
python -m infrastructure.database.migrations.init_db

# Run migrations
alembic upgrade head
```

### 4. Development Server

```bash
# Start FastAPI server
uvicorn infrastructure.api.fastapi.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Test Suite

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit/domain/
pytest tests/integration/
pytest tests/contract/

# Run with coverage
pytest --cov=src --cov-report=html
```

## Docker Development

### Development Container

```bash
# Build and start development environment
docker-compose up --build

# Run tests in container
docker-compose exec app pytest

# Access shell in container
docker-compose exec app bash
```

### Production Container

```bash
# Build production image
docker build -f docker/Dockerfile -t produktionscharge-api .

# Run production container
docker run -p 8000:8000 produktionscharge-api
```

## API Testing

### Interactive Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

### Sample API Calls

#### Create Production Batch

```bash
curl -X POST "http://localhost:8000/api/v1/production-batches" \
  -H "Content-Type: application/json" \
  -d '{
    "charge_number": "PRD-2026-00001",
    "created_by": "production_manager",
    "metadata": {
      "product_type": "electronic_component",
      "batch_size": 1000
    }
  }'
```

#### Release Production Batch

```bash
curl -X POST "http://localhost:8000/api/v1/production-batches/{charge_id}/release" \
  -H "Content-Type: application/json" \
  -d '{
    "released_by": "production_manager"
  }'
```

#### Perform Quality Inspection

```bash
curl -X POST "http://localhost:8000/api/v1/production-batches/{charge_id}/quality-inspection" \
  -H "Content-Type: application/json" \
  -d '{
    "inspector": "quality_inspector_01",
    "result": "pass",
    "findings": "All quality standards met. No defects found.",
    "measurements": {
      "voltage": 5.0,
      "current": 2.5,
      "temperature": 25.0
    }
  }'
```

#### Lock Production Batch

```bash
curl -X POST "http://localhost:8000/api/v1/production-batches/{charge_id}/lock" \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "Material shortage identified",
    "locked_by": "production_supervisor"
  }'
```

#### Complete Production Batch

```bash
curl -X POST "http://localhost:8000/api/v1/production-batches/{charge_id}/complete" \
  -H "Content-Type: application/json" \
  -d '{
    "completed_by": "production_manager"
  }'
```

## Development Workflow

### 1. Test-Driven Development (TDD)

```bash
# 1. Write failing test
pytest tests/unit/domain/entities/test_produktionscharge.py::TestProduktionscharge::test_release_batch -v

# 2. Implement domain logic
# Edit: src/domain/entities/produktionscharge.py

# 3. Run test again (should pass)
pytest tests/unit/domain/entities/test_produktionscharge.py::TestProduktionscharge::test_release_batch -v

# 4. Refactor if needed
# 5. Run all tests to ensure no regressions
pytest tests/unit/domain/
```

### 2. Integration Testing

```bash
# Test repository layer
pytest tests/integration/infrastructure/repositories/

# Test API endpoints
pytest tests/integration/infrastructure/api/

# Test event handling
pytest tests/integration/infrastructure/events/
```

### 3. Contract Testing

```bash
# Test API contracts against OpenAPI spec
pytest tests/contract/api/
```

## Domain Modeling Examples

### Entity Creation

```python
from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.value_objects.charge_number import ChargeNumber
from src.domain.value_objects.charge_status import ChargeStatus

# Create new production batch
charge = Produktionscharge.create(
    charge_number=ChargeNumber("PRD-2026-00001"),
    created_by="production_manager",
    metadata={"product_type": "electronic_component"}
)

# Release batch
charge.release(user="production_manager")

# Perform quality inspection
charge.perform_quality_inspection(
    result=QualityInspectionResult.PASS,
    inspector="quality_inspector_01",
    findings="All standards met"
)

# Complete batch
charge.complete(user="production_manager")
```

### Event Handling

```python
from src.domain.events.produktionscharge_events import ProduktionschargeFreigegeben

# Subscribe to events
@event_handler
def handle_batch_released(event: ProduktionschargeFreigegeben):
    # Update read models
    dashboard_service.update_charge_status(event.charge_id, event.charge_number)
    
    # Send notifications
    notification_service.notify_production_team(
        f"Batch {event.charge_number} released by {event.released_by}"
    )
```

## Common Development Tasks

### Adding New Domain Event

1. Create event class in `src/domain/events/produktionscharge_events.py`
2. Add event emission in domain entity methods
3. Create event handler in application layer
4. Add tests for event handling

### Adding New API Endpoint

1. Define use case in `src/application/use_cases/`
2. Implement repository interface if needed
3. Add FastAPI route in `src/infrastructure/api/fastapi/routes/`
4. Add contract tests

### Database Schema Changes

1. Update domain models
2. Create Alembic migration
3. Update repository implementations
4. Add integration tests

## Monitoring and Debugging

### Logging

```bash
# View application logs
docker-compose logs -f app

# Filter by level
docker-compose logs app | grep ERROR
```

### Performance Monitoring

```python
# Performance test with locust
locust -f tests/performance/load_test.py --host=http://localhost:8000
```

## Production Deployment

### Environment Variables

```bash
# Production environment
export DATABASE_URL=postgresql://user:pass@host:5432/produktionscharge
export SECRET_KEY=your-secret-key
export LOG_LEVEL=INFO
export CORS_ORIGINS=https://app.company.com
```

### Health Checks

```bash
# Application health
curl http://localhost:8000/health

# Database health
curl http://localhost:8000/health/db
```

## Troubleshooting

### Common Issues

1. **Database Connection**: Check DATABASE_URL and network connectivity
2. **Test Failures**: Ensure database is clean and migrations applied
3. **Import Errors**: Verify virtual environment activation
4. **Port Conflicts**: Change FastAPI port or kill conflicting processes

### Debug Mode

```bash
# Run with debugger
uvicorn infrastructure.api.fastapi.main:app --reload --debug
```

## Team Guidelines

### Code Style

- Follow PEP 8 and Black formatting
- Use type hints throughout codebase
- Write descriptive docstrings
- Keep methods small and focused

### Testing Standards

- Minimum 80% code coverage
- All domain logic must have unit tests
- All API endpoints must have contract tests
- Integration tests for critical paths

### Git Workflow

```bash
# Feature branch workflow
git checkout -b feature/new-charge-type
# ... develop and test ...
git add .
git commit -m "feat: add new charge type support"
git push origin feature/new-charge-type
# Create pull request
```