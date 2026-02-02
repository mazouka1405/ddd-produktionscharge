from typing import Dict, Any

from src.application.interfaces.repositories import ProduktionschargeRepository
from src.application.interfaces.event_publisher import EventPublisher
from src.domain.exceptions import (
    ProductionBatchNotFoundError,
    InvalidStatusTransitionError,
    RepositoryError,
)


class ReleaseProductionBatch:
    """Use case for releasing production batches"""

    def __init__(
        self, repository: ProduktionschargeRepository, event_publisher: EventPublisher
    ):
        self.repository = repository
        self.event_publisher = event_publisher

    def execute(self, request: Dict[str, Any]) -> Any:
        """Execute the release production batch use case"""

        # Validate request data
        self._validate_request(request)

        # Find the batch
        charge_number = request["charge_number"]
        batch = self.repository.find_by_charge_number(charge_number)

        if not batch:
            raise ProductionBatchNotFoundError(charge_number)

        # Release the batch
        batch.release(request["released_by"])

        # Save to repository
        try:
            saved_batch = self.repository.save(batch)
        except Exception as e:
            raise RepositoryError(f"Failed to save production batch: {str(e)}")

        # Return the saved batch
        return saved_batch

        # Publish domain events
        events = saved_batch.get_domain_events()
        if events:
            self.event_publisher.publish(events)

        return saved_batch

    def _validate_request(self, request: Dict[str, Any]) -> None:
        """Validate the release batch request"""
        if not request:
            raise ValueError("Request cannot be empty")

        # Required fields
        if "charge_number" not in request:
            raise ValueError("charge_number is required")

        if "released_by" not in request:
            raise ValueError("released_by is required")

        # Validate charge number
        charge_number = request["charge_number"]
        if not charge_number or not charge_number.strip():
            raise ValueError("charge_number cannot be empty")

        # Validate released_by
        released_by = request["released_by"]
        if not released_by or not released_by.strip():
            raise ValueError("released_by cannot be empty")
