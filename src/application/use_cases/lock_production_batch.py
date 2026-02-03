from datetime import datetime
from typing import Dict, Any
import logging

from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.services.charge_status_transition_service import (
    ChargeStatusTransitionService,
)
from src.application.interfaces.repositories import ProduktionschargeRepository
from src.application.interfaces.event_publisher import EventPublisher

# Setup audit logger
audit_logger = logging.getLogger("batch_lock_audit")


class LockProductionBatch:
    """Use case for locking a production batch"""

    def __init__(
        self,
        repository: ProduktionschargeRepository,
        event_publisher: EventPublisher,
        status_transition_service: ChargeStatusTransitionService,
    ):
        self.repository = repository
        self.event_publisher = event_publisher
        self.status_transition_service = status_transition_service

    def execute(self, request: Dict[str, Any]) -> Produktionscharge:
        """
        Lock a production batch with validation and event publishing

        Args:
            request: Dictionary containing:
                - charge_number: str - The charge number to lock
                - locked_by: str - Who is locking the batch
                - lock_reason: str - Reason for locking
                - locked_at: datetime (optional) - When the lock occurred

        Returns:
            Produktionscharge: The locked batch

        Raises:
            ValueError: If validation fails
        """
        # Extract and validate request data
        charge_number = request.get("charge_number")
        locked_by = request.get("locked_by")
        lock_reason = request.get("lock_reason")
        locked_at = request.get("locked_at", datetime.now())

        # Validate required fields
        if not charge_number or not isinstance(charge_number, str):
            raise ValueError("charge_number is required and must be a string")

        if not locked_by or not isinstance(locked_by, str) or not locked_by.strip():
            raise ValueError("locked_by is required and cannot be empty")

        if (
            not lock_reason
            or not isinstance(lock_reason, str)
            or not lock_reason.strip()
        ):
            raise ValueError("lock_reason is required and cannot be empty")

        # Find the production batch
        batch = self.repository.find_by_charge_number(charge_number)
        if not batch:
            raise ValueError(
                f"Production batch with charge number {charge_number} not found"
            )

        # Validate status transition using domain service
        if not self.status_transition_service.can_lock(batch):
            current_status = (
                batch.status.value if hasattr(batch, "status") else "unknown"
            )
            raise ValueError(f"Batch with status {current_status} cannot be locked")

        # Log audit information before locking
        audit_logger.info(
            "BATCH_LOCK_ATTEMPT",
            extra={
                "charge_number": charge_number,
                "locked_by": locked_by,
                "lock_reason": lock_reason,
                "current_status": batch.status.value,
                "timestamp": datetime.now().isoformat(),
                "request_source": "api",
            },
        )

        # Perform the lock operation
        batch.lock(locked_by.strip(), lock_reason.strip(), locked_at)

        # Save the batch
        saved_batch = self.repository.save(batch)

        # Publish domain events
        events = batch.get_domain_events()
        if events:
            for event in events:
                self.event_publisher.publish(event)

        # Log successful lock operation
        audit_logger.info(
            "BATCH_LOCK_SUCCESS",
            extra={
                "charge_number": charge_number,
                "locked_by": locked_by,
                "lock_reason": lock_reason,
                "new_status": saved_batch.status.value,
                "timestamp": datetime.now().isoformat(),
                "batch_id": saved_batch.id,
            },
        )

        # Clear published events
        batch.clear_domain_events()

        return saved_batch
