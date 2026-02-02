<!--
Sync Impact Report:
Version change: 1.0.0 → 1.1.0
Modified principles: None (principles preserved, enhanced with specific requirements)
Added sections: Technology Stack Specification, Domain Model Definition, Event System, Read Model Architecture
Removed sections: None
Templates requiring updates: ✅ plan-template.md, ✅ spec-template.md, ✅ tasks-template.md, ✅ checklist-template.md
Follow-up TODOs: None
-->

# My-DDD-Project Constitution

## Core Principles

### I. Domain-Driven Design First
Every feature must start with domain modeling; Bounded contexts define service boundaries; Domain entities encapsulate business logic; Infrastructure concerns are separated from domain logic.

### II. Test-First (NON-NEGOTIABLE)
TDD mandatory: Tests written → User approved → Tests fail → Then implement; Red-Green-Refactor cycle strictly enforced; Unit tests for domain logic, integration tests for application flows.

### III. Explicit Architecture
Clean Architecture layers: Domain (entities, value objects, services), Application (use cases, interfaces), Infrastructure (repositories, external services); Dependencies point inward; No circular dependencies between layers.

### IV. Integration Testing
Focus areas requiring integration tests: New bounded context interactions, Repository implementations, External service integrations, Event-driven communication between contexts.

### V. Observability
Structured logging required; Domain events must be logged; Cross-cutting concerns (logging, metrics) handled via middleware; Performance monitoring for critical domain operations.

## Architecture Standards

### Technology Stack Specification
- **Language**: Python 3.12+
- **ORM**: SQLAlchemy with SQLite database
- **Web Framework**: FastAPI for HTTP APIs
- **Testing**: pytest + pytest-mock for unit and integration testing
- **Containerization**: Docker for deployment and environment consistency
- **Domain layer**: Plain Python classes (no framework dependencies)
- **Application layer**: Use case interfaces with dependency injection
- **Infrastructure layer**: SQLAlchemy repositories, FastAPI endpoints
- **Testing**: Domain logic testable without infrastructure

### Domain Model Definition
- **Primary Aggregate**: Produktionscharge (Production Batch)
- **Status Values**: freigegeben (released), geprüft (inspected), gesperrt (locked), abgeschlossen (completed)
- **Bounded Context**: Production Charge Management
- **Entity Rules**: Each Produktionscharge maintains status transitions and business invariants

### Event System
- **ProduktionschargeFreigegeben**: Fired when production batch is released
- **QualitätsprüfungDurchgeführt**: Fired when quality inspection is completed
- **ProduktionschargeGesperrt**: Fired when production batch is locked
- **ProduktionschargeAbgeschlossen**: Fired when production batch is completed
- **Event Requirements**: All domain events must be logged and contain aggregate ID, timestamp, and event data

### Read Model Architecture
- **ChargeStatusDashboard**: Read model for production batch status overview
- **Qualitätsbericht**: Read model for quality inspection reports
- **Read Model Rules**: Must be eventually consistent; Updated via domain events; Query-optimized for specific use cases

### Bounded Context Rules
Each context owns its data and business rules; Context communication via well-defined interfaces; Shared kernel minimized to essential shared concepts; Anti-corruption layer for external integrations.

## Development Workflow

### Code Review Requirements
All PRs must verify domain model integrity; Architecture layering compliance; Test coverage for domain logic; No direct infrastructure dependencies in domain layer.

### Quality Gates
Domain unit tests must pass before integration; Architecture compliance checks; Business rule validation; Performance benchmarks for critical paths.

## Governance

Constitution supersedes all other practices; Amendments require documentation, team approval, and migration plan; All PRs/reviews must verify compliance; Architectural complexity must be justified with domain requirements; Use this constitution as runtime development guidance.

**Version**: 1.1.0 | **Ratified**: 2026-01-01 | **Last Amended**: 2026-01-22
