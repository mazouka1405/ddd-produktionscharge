# API Reference

This document provides detailed API reference for the Produktionscharge system.

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication

Currently, the API does not require authentication. In production, implement JWT or OAuth2.

## Response Format

All responses follow this structure:

### Success Response
```json
{
  "field1": "value1",
  "field2": "value2",
  ...
}
```

### Error Response
```json
{
  "detail": "Error description"
}
```

## Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 404 | Not Found |
| 422 | Validation Error |
| 500 | Internal Server Error |

## Endpoints

### Production Batches

#### Create Production Batch

**POST** `/production-batches`

Creates a new production batch.

**Request Body:**
```json
{
  "charge_number": "CH-2024-001",
  "product_name": "Product A",
  "quantity": 1000,
  "production_line": "Line 1"
}
```

**Response:**
```json
{
  "id": "uuid-string",
  "charge_number": "CH-2024-001",
  "status": "erstellt",
  "product_name": "Product A",
  "quantity": 1000,
  "production_line": "Line 1",
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:00:00Z",
  "released_at": null,
  "released_by": null,
  "locked_at": null,
  "locked_by": null,
  "lock_reason": null,
  "completed_at": null,
  "completed_by": null,
  "completion_notes": null,
  "archive_location": null,
  "archive_date": null
}
```

#### Get Production Batch

**GET** `/production-batches/{charge_id}`

Retrieves details of a specific production batch.

**Path Parameters:**
- `charge_id` (string): The charge number of the batch

**Response:** Same as Create Production Batch response

#### Release Production Batch

**POST** `/production-batches/{charge_id}/release`

Releases a production batch into production.

**Path Parameters:**
- `charge_id` (string): The charge number of the batch

**Request Body:**
```json
{
  "released_by": "production_manager_001"
}
```

**Response:** Updated production batch with status `freigegeben`

#### Lock Production Batch

**POST** `/production-batches/{charge_id}/lock`

Locks a production batch (prevents further operations).

**Path Parameters:**
- `charge_id` (string): The charge number of the batch

**Request Body:**
```json
{
  "locked_by": "supervisor_001",
  "lock_reason": "Quality issue detected"
}
```

**Response:** Updated production batch with status `gesperrt`

#### Complete Production Batch

**POST** `/production-batches/{charge_id}/complete`

Completes a production batch (final state).

**Path Parameters:**
- `charge_id` (string): The charge number of the batch

**Request Body:**
```json
{
  "completed_by": "production_manager_001",
  "completion_notes": "Production completed successfully",
  "archive_location": "Warehouse A",
  "archive_date": "2024-01-15T10:00:00Z"
}
```

**Response:** Updated production batch with status `abgeschlossen`

### Analytics

#### Production Trends

**GET** `/analytics/production-trends`

Retrieves production trends analytics.

**Query Parameters:**
- `days` (integer, optional): Number of days to analyze (default: 30, max: 365)

**Response:**
```json
{
  "trends": [
    {
      "date": "2024-01-15",
      "total_batches": 10,
      "released_batches": 5,
      "completed_batches": 3,
      "locked_batches": 1,
      "inspected_batches": 4,
      "average_quantity": 150.5,
      "production_lines": {
        "Line A": 6,
        "Line B": 4
      }
    }
  ],
  "summary": {
    "total_period_batches": 18,
    "most_active_day": {
      "date": "2024-01-15",
      "batches": 10
    },
    "most_active_production_line": {
      "line": "Line A",
      "batches": 11
    },
    "average_daily_batches": 9.0,
    "completion_rate": 27.78
  },
  "production_line_trends": {
    "Line A": [...],
    "Line B": [...]
  }
}
```

#### Real-time Monitoring

**GET** `/analytics/real-time-monitoring`

Retrieves real-time monitoring data.

**Response:**
```json
{
  "system_health": {
    "total_active_batches": 10,
    "batches_created_today": 5,
    "batches_released_today": 3,
    "batches_completed_today": 2,
    "average_processing_time": 45.5,
    "error_rate": 5.0,
    "system_load": {
      "cpu_usage": 50.0,
      "memory_usage": 62.8,
      "database_connections": 8,
      "api_requests_per_minute": 124
    }
  },
  "active_batches": [...],
  "production_lines": [...],
  "recent_activity": [...],
  "timestamp": "2024-01-15T12:00:00Z"
}
```

## Data Models

### ProductionBatchResponse

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique identifier |
| `charge_number` | string | Human-readable charge number |
| `status` | string | Current status (erstellt, freigegeben, geprüft, gesperrt, abgeschlossen) |
| `product_name` | string | Name of the product |
| `quantity` | integer | Production quantity |
| `production_line` | string | Production line identifier |
| `created_at` | string | Creation timestamp (ISO 8601) |
| `updated_at` | string | Last update timestamp (ISO 8601) |
| `released_at` | string | Release timestamp (ISO 8601, nullable) |
| `released_by` | string | Who released the batch (nullable) |
| `locked_at` | string | Lock timestamp (ISO 8601, nullable) |
| `locked_by` | string | Who locked the batch (nullable) |
| `lock_reason` | string | Reason for locking (nullable) |
| `completed_at` | string | Completion timestamp (ISO 8601, nullable) |
| `completed_by` | string | Who completed the batch (nullable) |
| `completion_notes` | string | Completion notes (nullable) |
| `archive_location` | string | Archive location (nullable) |
| `archive_date` | string | Archive date (ISO 8601, nullable) |

## Error Handling

### Validation Errors (422)

Validation errors return detailed field information:

```json
{
  "detail": [
    {
      "loc": ["body", "field_name"],
      "msg": "field is required",
      "type": "value_error.missing"
    }
  ]
}
```

### Business Rule Errors (422)

Business rule violations return descriptive messages:

```json
{
  "detail": "Batch with status erstellt cannot be completed. Quality inspection is required."
}
```

### Not Found Errors (404)

```json
{
  "detail": "Production batch with charge number CH-999 not found"
}
```

## Rate Limiting

Currently not implemented. Add rate limiting for production:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.get("/api/v1/production-batches")
@limiter.limit("100/minute")
async def get_batches():
    ...
```

## Pagination

Currently not implemented. Add pagination for list endpoints:

```python
@app.get("/api/v1/production-batches")
async def get_batches(page: int = 1, size: int = 20):
    skip = (page - 1) * size
    batches = repository.get_all(skip=skip, limit=size)
    return batches
```

## WebSocket

### Real-time Updates

Connect to WebSocket for real-time dashboard updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/dashboard');

ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('Dashboard update:', data);
};
```

**Message Types:**
- `initial_snapshot`: Initial dashboard data
- `dashboard_update`: Periodic updates
- `batch_update`: Specific batch changes
- `system_alert`: System notifications