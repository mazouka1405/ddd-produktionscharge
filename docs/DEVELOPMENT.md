# Development Guide

This guide covers development practices, coding standards, and contribution guidelines for the Produktionscharge system.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Project Structure](#project-structure)
3. [Coding Standards](#coding-standards)
4. [Testing](#testing)
5. [Debugging](#debugging)
6. [Contributing](#contributing)

## Getting Started

### Prerequisites

- Python 3.12+
- Poetry (dependency management)
- Git
- SQLite (development database)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd my-ddd-project
   ```

2. **Install dependencies**
   ```bash
   poetry install
   ```

3. **Activate virtual environment**
   ```bash
   poetry shell
   ```

4. **Set up environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Initialize database**
   ```bash
   alembic upgrade head
   ```

6. **Run the application**
   ```bash
   poetry run python src/main.py
   ```

### Development Workflow

1. Create a feature branch
2. Make changes following coding standards
3. Write tests for new functionality
4. Run test suite
5. Update documentation
6. Submit pull request

## Project Structure

```
my-ddd-project/
├── src/                          # Source code
│   ├── domain/                   # Domain layer
│   │   ├── entities/            # Domain entities
│   │   ├── value_objects/       # Value objects
│   │   ├── services/            # Domain services
│   │   └── events/              # Domain events
│   ├── application/             # Application layer
│   │   ├── use_cases/           # Use cases
│   │   ├── interfaces/          # Application interfaces
│   │   └── validation.py        # Application validation
│   ├── infrastructure/           # Infrastructure layer
│   │   ├── api/                 # API endpoints
│   │   ├── database/            # Database configuration
│   │   └── repositories/        # Repository implementations
│   ├── presentation/            # Presentation layer
│   │   └── read_models/         # Read models
│   └── main.py                  # Application entry point
├── tests/                        # Test suite
│   ├── unit/                    # Unit tests
│   ├── integration/             # Integration tests
│   └── contract/                # Contract tests
├── docs/                         # Documentation
├── specs/                        # Specifications
├── alembic/                      # Database migrations
├── pyproject.toml               # Poetry configuration
└── README.md                    # Project overview
```

## Coding Standards

### Python Standards

Follow PEP 8 and these additional guidelines:

#### Naming Conventions

```python
# Classes: PascalCase
class ProductionBatch:
    pass

# Functions and variables: snake_case
def create_production_batch():
    batch_id = "batch_001"

# Constants: UPPER_SNAKE_CASE
MAX_BATCH_SIZE = 10000

# Private members: prefix with underscore
class ProductionBatch:
    def __init__(self):
        self._domain_events = []
        self.__private_field = "value"
```

#### Type Hints

Use type hints for all public interfaces:

```python
from typing import List, Optional, Dict, Any
from datetime import datetime

def create_batch(
    charge_number: str,
    product_name: str,
    quantity: int,
    production_line: str
) -> ProductionBatch:
    """Create a new production batch."""
    pass
```

#### Docstrings

Use Google-style docstrings:

```python
def release_batch(batch: ProductionBatch, released_by: str) -> None:
    """Release a production batch into production.
    
    Args:
        batch: The production batch to release.
        released_by: Identifier of who is releasing the batch.
        
    Raises:
        ValueError: If batch cannot be released.
        
    Returns:
        None
    """
    pass
```

### Domain-Driven Design Guidelines

#### Entity Design

```python
class Produktionscharge:
    """Production batch aggregate root."""
    
    def __init__(self, id: str, charge_number: str, ...):
        self.id = id
        self.charge_number = charge_number
        self._domain_events: List[DomainEvent] = []
    
    @classmethod
    def create(cls, ...) -> "Produktionscharge":
        """Factory method for entity creation."""
        pass
    
    def release(self, released_by: str) -> None:
        """Business method for releasing batch."""
        # Validate business rules
        # Update state
        # Generate domain events
        pass
```

#### Value Object Design

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class ChargeNumber:
    """Value object for charge numbers."""
    value: str
    
    def __post_init__(self):
        if not self.value or not self.value.startswith("CH-"):
            raise ValueError("Invalid charge number format")
```

#### Service Design

```python
class ChargeNumberGenerator:
    """Domain service for generating charge numbers."""
    
    def generate(self) -> ChargeNumber:
        """Generate a unique charge number."""
        pass
```

### Error Handling

#### Custom Exceptions

```python
class DomainException(Exception):
    """Base domain exception."""
    pass

class InvalidStatusTransitionError(DomainException):
    """Raised when invalid status transition is attempted."""
    pass
```

#### Exception Handling

```python
def release_batch(batch: ProductionBatch, released_by: str) -> None:
    try:
        # Business logic
        batch.release(released_by)
    except InvalidStatusTransitionError as e:
        # Log and re-raise
        logger.error(f"Invalid transition: {e}")
        raise
    except Exception as e:
        # Handle unexpected errors
        logger.exception("Unexpected error in release_batch")
        raise RuntimeError("Failed to release batch") from e
```

## Testing

### Test Structure

```
tests/
├── unit/                    # Unit tests
│   ├── domain/             # Domain layer tests
│   ├── application/        # Application layer tests
│   └── infrastructure/     # Infrastructure tests
├── integration/             # Integration tests
├── contract/                # Contract tests
└── conftest.py             # Pytest configuration
```

### Unit Tests

```python
import pytest
from unittest.mock import Mock

class TestProduktionscharge:
    """Unit tests for Produktionscharge entity."""
    
    def test_release_success(self):
        """Test successful batch release."""
        # Arrange
        batch = Produktionscharge.create("CH-001", "Product", 100, "Line-1")
        
        # Act
        batch.release("manager_001")
        
        # Assert
        assert batch.status == ChargeStatus.FREIGEBEBEN
        assert batch.released_by == "manager_001"
    
    def test_release_already_released_fails(self):
        """Test releasing already released batch fails."""
        # Arrange
        batch = Produktionscharge.create("CH-001", "Product", 100, "Line-1")
        batch.release("manager_001")
        
        # Act & Assert
        with pytest.raises(ValueError, match="already released"):
            batch.release("manager_002")
```

### Integration Tests

```python
import pytest
from fastapi.testclient import TestClient

class TestBatchReleaseIntegration:
    """Integration tests for batch release."""
    
    def test_release_batch_workflow(self, client: TestClient):
        """Test complete batch release workflow."""
        # Create batch
        create_response = client.post("/api/v1/production-batches", json={
            "charge_number": "CH-001",
            "product_name": "Product",
            "quantity": 100,
            "production_line": "Line-1"
        })
        assert create_response.status_code == 200
        
        # Release batch
        release_response = client.post("/api/v1/production-batches/CH-001/release", json={
            "released_by": "manager_001"
        })
        assert release_response.status_code == 200
        
        # Verify status
        batch_data = release_response.json()
        assert batch_data["status"] == "freigegeben"
```

### Contract Tests

```python
class TestBatchReleaseContract:
    """Contract tests for batch release API."""
    
    def test_release_endpoint_contract(self, client: TestClient):
        """Test API contract for batch release."""
        response = client.post("/api/v1/production-batches/CH-001/release", json={
            "released_by": "manager_001"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "status" in data
        assert "released_at" in data
```

### Test Configuration

```python
# conftest.py
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.main import app
from src.infrastructure.database.database import get_db, Base

@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)

@pytest.fixture
def test_db():
    """Test database fixture."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
```

### Running Tests

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src --cov-report=html

# Run specific test file
poetry run pytest tests/unit/domain/entities/test_produktionscharge.py

# Run with verbose output
poetry run pytest -v

# Run only failed tests
poetry run pytest --lf
```

## Debugging

### Logging Configuration

```python
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/application.log'),
        logging.StreamHandler()
    ]
)

# Domain logger
domain_logger = logging.getLogger('domain')

# Use in code
domain_logger.info("Creating production batch", extra={
    'charge_number': charge_number,
    'product_name': product_name
})
```

### Debugging Tips

1. **Use logging extensively**
2. **Write debug tests**
3. **Use pdb for step-through debugging**
4. **Check database state**
5. **Validate domain invariants**

```python
import pdb

def complex_business_logic(batch: ProductionBatch):
    pdb.set_trace()  # Breakpoint
    # Debug code here
    pass
```

## Contributing

### Pull Request Process

1. **Fork** the repository
2. **Create** a feature branch
3. **Make** your changes
4. **Add** tests
5. **Ensure** all tests pass
6. **Update** documentation
7. **Submit** pull request

### Code Review Checklist

- [ ] Code follows style guidelines
- [ ] Tests are included and passing
- [ ] Documentation is updated
- [ ] No hardcoded values
- [ ] Error handling is appropriate
- [ ] Logging is added where needed
- [ ] Security considerations are addressed

### Commit Messages

Use conventional commit format:

```
feat: add batch completion functionality
fix: resolve status transition validation issue
docs: update API documentation
test: add integration tests for batch release
refactor: extract charge number generator service
```

### Pre-commit Hooks

```bash
# Install pre-commit
poetry run pre-commit install

# Run manually
poetry run pre-commit run --all-files
```

### Performance Considerations

- Use database indexes
- Implement pagination
- Cache frequently accessed data
- Optimize queries
- Monitor memory usage

### Security Guidelines

- Validate all inputs
- Use parameterized queries
- Implement authentication/authorization
- Log security events
- Keep dependencies updated