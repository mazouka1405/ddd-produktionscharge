# Data Model: Produktionscharge Aggregate

**Date**: 2026-01-22  
**Feature**: 001-produktionscharge  
**Purpose**: Domain entities, value objects, and relationships

## Core Entities

### Produktionscharge (Aggregate Root)

```python
class Produktionscharge:
    """Production batch aggregate managing lifecycle and business invariants"""
    
    # Fields
    id: UUID  # Primary identifier
    charge_number: ChargeNumber  # Unique business identifier
    status: ChargeStatus  # Current state
    created_at: datetime
    updated_at: datetime
    created_by: str  # User who created the batch
    metadata: dict  # Additional batch information
    
    # Relations
    quality_inspections: List[QualityInspection]
    
    # Business Methods
    def release(self, user: str) -> None
    def perform_quality_inspection(self, result: QualityInspectionResult, inspector: str) -> None
    def lock(self, reason: str, user: str) -> None
    def complete(self, user: str) -> None
```

### QualityInspection

```python
class QualityInspection:
    """Quality control inspection results"""
    
    # Fields
    id: UUID
    charge_id: UUID  # Foreign key to Produktionscharge
    inspection_date: datetime
    inspector: str
    result: QualityInspectionResult
    findings: str  # Detailed inspection notes
    measurements: dict  # Optional measurement data
```

## Value Objects

### ChargeStatus (Enum)

```python
class ChargeStatus(Enum):
    FREIGEGEBEN = "freigegeben"  # Released for production
    GEPRÜFT = "geprüft"          # Quality inspected
    GESPERRT = "gesperrt"        # Locked/blocked
    ABGESCHLOSSEN = "abgeschlossen"  # Completed
```

**State Transition Rules**:
- NEW → FREIGEGEBEN: release_production_batch use case
- FREIGEGEBEN → GEPRÜFT: perform_quality_inspection (pass)
- FREIGEGEBEN → GESPERRT: perform_quality_inspection (fail) OR lock_production_batch
- GEPRÜFT → ABGESCHLOSSEN: complete_production_batch
- GEPRÜFT → GESPERRT: lock_production_batch
- GESPERRT → (manual unlock required)

### ChargeNumber

```python
class ChargeNumber:
    """Unique production batch identifier"""
    
    # Fields
    value: str  # Format: PRD-YYYY-XXXXX
    
    # Validation rules
    # - Must be unique across all charges
    # - Format: PRD-{year}-{5-digit sequential}
    # - Generated automatically by ChargeNumberGenerator
```

### QualityInspectionResult (Enum)

```python
class QualityInspectionResult(Enum):
    PASS = "pass"      # Quality standards met
    FAIL = "fail"      # Quality standards not met
    PENDING = "pending"  # Inspection in progress
```

## Domain Events

### ProduktionschargeFreigegeben

```python
class ProduktionschargeFreigegeben:
    charge_id: UUID
    charge_number: str
    released_by: str
    released_at: datetime
```

### QualitätsprüfungDurchgeführt

```python
class QualitätsprüfungDurchgeführt:
    charge_id: UUID
    charge_number: str
    inspection_result: QualityInspectionResult
    inspector: str
    inspected_at: datetime
```

### ProduktionschargeGesperrt

```python
class ProduktionschargeGesperrt:
    charge_id: UUID
    charge_number: str
    reason: str
    locked_by: str
    locked_at: datetime
```

### ProduktionschargeAbgeschlossen

```python
class ProduktionschargeAbgeschlossen:
    charge_id: UUID
    charge_number: str
    completed_by: str
    completed_at: datetime
```

## Database Schema

### produktionscharge Table

```sql
CREATE TABLE produktionscharge (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    charge_number VARCHAR(20) UNIQUE NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('freigegeben', 'geprüft', 'gesperrt', 'abgeschlossen')),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    created_by VARCHAR(100) NOT NULL,
    metadata JSONB
);

CREATE INDEX idx_produktionscharge_charge_number ON produktionscharge(charge_number);
CREATE INDEX idx_produktionscharge_status ON produktionscharge(status);
CREATE INDEX idx_produktionscharge_status_created ON produktionscharge(status, created_at);
```

### quality_inspection Table

```sql
CREATE TABLE quality_inspection (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    charge_id UUID NOT NULL REFERENCES produktionscharge(id) ON DELETE CASCADE,
    inspection_date TIMESTAMP NOT NULL DEFAULT NOW(),
    inspector VARCHAR(100) NOT NULL,
    result VARCHAR(20) NOT NULL CHECK (result IN ('pass', 'fail', 'pending')),
    findings TEXT,
    measurements JSONB
);

CREATE INDEX idx_quality_inspection_charge_id ON quality_inspection(charge_id);
CREATE INDEX idx_quality_inspection_date ON quality_inspection(inspection_date);
```

### domain_events Table

```sql
CREATE TABLE domain_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type VARCHAR(100) NOT NULL,
    aggregate_id UUID NOT NULL,
    aggregate_type VARCHAR(50) NOT NULL DEFAULT 'produktionscharge',
    event_data JSONB NOT NULL,
    occurred_at TIMESTAMP NOT NULL DEFAULT NOW(),
    processed BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_domain_events_aggregate ON domain_events(aggregate_id, occurred_at);
CREATE INDEX idx_domain_events_type ON domain_events(event_type);
CREATE INDEX idx_domain_events_processed ON domain_events(processed) WHERE processed = FALSE;
```

## Read Models

### ChargeStatusDashboard

```python
class ChargeStatusDashboard:
    """Read model for production batch status overview"""
    
    charge_id: UUID
    charge_number: str
    status: ChargeStatus
    created_at: datetime
    created_by: str
    last_status_change: datetime
    quality_status: Optional[str]  # Latest quality result
    active_locks: int  # Count of active locks
```

### Qualitätsbericht

```python
class Qualitätsbericht:
    """Read model for quality inspection reports"""
    
    charge_id: UUID
    charge_number: str
    inspection_count: int
    pass_rate: float
    latest_inspection_date: datetime
    quality_trend: str  # improving, stable, declining
    critical_findings: List[str]
```

## Validation Rules

### Produktionscharge Invariants

1. **Charge Number Uniqueness**: Each ChargeNumber must be unique across all charges
2. **Status Transition Rules**: Only valid state transitions allowed
3. **Quality Inspection Required**: Cannot complete without successful quality inspection
4. **Business Rules**: 
   - Cannot complete a locked batch
   - Cannot perform quality inspection on completed batch
   - Cannot release batch without required metadata

### QualityInspection Invariants

1. **Inspector Authorization**: Only authorized quality inspectors can create inspections
2. **Result Validation**: Inspection results must include findings for failed inspections
3. **Temporal Consistency**: Inspection date cannot be in the future
4. **Single Active Inspection**: Only one active inspection per charge at a time