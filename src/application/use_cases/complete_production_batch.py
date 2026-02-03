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
audit_logger = logging.getLogger("batch_completion_audit")


class CompleteProductionBatch:
    """Use case for completing a production batch"""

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
        Complete a production batch with validation and event publishing

        Args:
            request: Dictionary containing:
                - charge_number: str - The charge number to complete
                - completed_by: str - Who is completing batch
                - completion_notes: str - Notes about completion
                - completed_at: datetime (optional) - When completion occurred
                - archive_location: str (optional) - Where batch is archived
                - archive_date: datetime (optional) - When batch was archived

        Returns:
            Produktionscharge: The completed batch

        Raises:
            ValueError: If validation fails
        """
        # Extract and validate request data
        charge_number = request.get("charge_number")
        completed_by = request.get("completed_by")
        completion_notes = request.get("completion_notes")
        completed_at = request.get("completed_at", datetime.now())
        archive_location = request.get("archive_location")
        archive_date = request.get("archive_date")

        # Validate required fields
        if not charge_number or not isinstance(charge_number, str):
            raise ValueError("charge_number is required and must be a string")

        if (
            not completed_by
            or not isinstance(completed_by, str)
            or not completed_by.strip()
        ):
            raise ValueError("completed_by is required and cannot be empty")

        if (
            not completion_notes
            or not isinstance(completion_notes, str)
            or not completion_notes.strip()
        ):
            raise ValueError("completion_notes is required and cannot be empty")

        # Find production batch
        batch = self.repository.find_by_charge_number(charge_number)
        if not batch:
            raise ValueError(
                f"Production batch with charge number {charge_number} not found"
            )

        # Validate completion prerequisites using domain service
        validation_result, error_message = (
            self.status_transition_service.validate_transition_for_business_rules(
                batch,
                batch.status.__class__.ABGESCHLOSSEN
                if hasattr(batch.status, "__class__")
                else None,
                {"completion_request": True},
            )
        )

        if not validation_result:
            raise ValueError(error_message)

        # Additional business validation: quality inspection required
        if not self._is_quality_inspection_complete(batch):
            raise ValueError("Quality inspection is required before batch completion")

        # Log audit information before completion
        audit_logger.info(
            "BATCH_COMPLETION_ATTEMPT",
            extra={
                "charge_number": charge_number,
                "completed_by": completed_by,
                "completion_notes": completion_notes,
                "current_status": batch.status.value
                if hasattr(batch, "status")
                else "unknown",
                "timestamp": datetime.now().isoformat(),
                "request_source": "api",
                "archive_location": archive_location,
                "archive_date": archive_date.isoformat() if archive_date else None,
            },
        )

        # Perform completion operation
        batch.complete(
            completed_by.strip(),
            completion_notes.strip(),
            completed_at,
            archive_location,
            archive_date,
        )

        # Save batch
        saved_batch = self.repository.save(batch)

        # Publish domain events
        events = batch.get_domain_events()
        if events:
            for event in events:
                self.event_publisher.publish(event)

        # Log successful completion operation
        audit_logger.info(
            "BATCH_COMPLETION_SUCCESS",
            extra={
                "charge_number": charge_number,
                "completed_by": completed_by,
                "completion_notes": completion_notes,
                "new_status": saved_batch.status.value,
                "timestamp": datetime.now().isoformat(),
                "batch_id": saved_batch.id,
                "archive_location": archive_location,
                "archive_date": archive_date.isoformat() if archive_date else None,
            },
        )

        # Log archiving information if provided
        if archive_location:
            self._log_archiving_info(saved_batch, archive_location, archive_date)

        # Clear published events
        batch.clear_domain_events()

        return saved_batch

    def _is_quality_inspection_complete(self, batch: Produktionscharge) -> bool:
        """
        Check if quality inspection has been completed

        Args:
            batch: The production batch to check

        Returns:
            bool: True if quality inspection is complete, False otherwise
        """
        # Business rule: Batch must be in GEPRÜFT status to be completed
        from domain.value_objects.charge_status import ChargeStatus

        return batch.status == ChargeStatus.GEPRÜFT

    def _log_archiving_info(
        self,
        batch: Produktionscharge,
        archive_location: str,
        archive_date: datetime = None,
    ):
        """
        Log archiving information for audit trail

        Args:
            batch: The completed batch
            archive_location: Where the batch is archived
            archive_date: When archiving occurred
        """
        archive_audit_logger = logging.getLogger("batch_archiving_audit")

        archive_audit_logger.info(
            "BATCH_ARCHIVED",
            extra={
                "charge_number": batch.charge_number,
                "batch_id": batch.id,
                "archive_location": archive_location,
                "archive_date": archive_date.isoformat()
                if archive_date
                else datetime.now().isoformat(),
                "archived_by": batch.completed_by
                if hasattr(batch, "completed_by")
                else "unknown",
                "timestamp": datetime.now().isoformat(),
            },
        )
