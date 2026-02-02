import logging
from typing import Optional
from datetime import datetime

from src.infrastructure.logging import get_logger


class BatchOperationLogger:
    """Logger for batch creation and release operations"""

    def __init__(self):
        self.logger = get_logger(__name__)

    def log_batch_created(self, batch, created_by: Optional[str] = "system"):
        """Log batch creation event"""
        self.logger.info(
            "Production batch created",
            extra={
                "event_type": "BATCH_CREATED",
                "aggregate_id": batch.id,
                "charge_number": str(batch.charge_number),
                "product_name": batch.product_name,
                "quantity": batch.quantity,
                "production_line": batch.production_line,
                "created_by": created_by,
                "status": batch.status.value,
            },
        )

        # Log domain events
        events = batch.get_domain_events()
        if events:
            self._log_domain_events(batch.id, events)

    def log_batch_released(self, batch, released_by: str):
        """Log batch release event"""
        self.logger.info(
            "Production batch released",
            extra={
                "event_type": "BATCH_RELEASED",
                "aggregate_id": batch.id,
                "charge_number": str(batch.charge_number),
                "released_by": released_by,
                "previous_status": "erstellt",  # Simplified
                "new_status": batch.status.value,
                "released_at": batch.released_at.isoformat()
                if batch.released_at
                else None,
            },
        )

        # Log domain events
        events = batch.get_domain_events()
        if events:
            self._log_domain_events(batch.id, events)

    def log_operation_error(
        self, operation: str, error: Exception, charge_id: Optional[str] = None
    ):
        """Log operation error with context"""
        self.logger.error(
            f"Batch operation failed: {operation}",
            extra={
                "event_type": "OPERATION_ERROR",
                "operation": operation,
                "error_message": str(error),
                "error_type": type(error).__name__,
                "charge_id": charge_id,
            },
        )

    def log_repository_error(
        self, operation: str, error: Exception, charge_id: Optional[str] = None
    ):
        """Log repository operation error"""
        self.logger.error(
            f"Repository error during {operation}",
            extra={
                "event_type": "REPOSITORY_ERROR",
                "operation": operation,
                "error_message": str(error),
                "error_type": type(error).__name__,
                "charge_id": charge_id,
            },
        )

    def _log_domain_events(self, aggregate_id: str, events):
        """Log domain events"""
        for event in events:
            self.logger.info(
                f"Domain event: {event.event_type}",
                extra={
                    "event_type": event.event_type,
                    "aggregate_id": aggregate_id,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            )
