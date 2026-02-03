from typing import Dict, Any

from src.application.interfaces.repositories import ProduktionschargeRepository
from src.application.interfaces.event_publisher import EventPublisher
from src.domain.value_objects.quality_inspection_result import QualityInspectionResult
from src.domain.services.quality_inspection_service import QualityInspectionService
from src.domain.services.charge_status_transition_service import (
    ChargeStatusTransitionService,
)
from src.domain.exceptions import (
    ProductionBatchNotFoundError,
    InvalidStatusTransitionError,
    RepositoryError,
)


class PerformQualityInspection:
    """Use case for performing quality inspection on production batches"""

    def __init__(
        self,
        repository: ProduktionschargeRepository,
        event_publisher: EventPublisher,
        inspection_service: QualityInspectionService = None,
        transition_service: ChargeStatusTransitionService = None,
    ):
        self.repository = repository
        self.event_publisher = event_publisher
        self.inspection_service = inspection_service or QualityInspectionService()
        self.transition_service = transition_service or ChargeStatusTransitionService()

    def execute(self, request: Dict[str, Any]) -> Any:
        """Execute the quality inspection use case"""

        # Validate request data
        self._validate_request(request)

        # Find the batch
        charge_number = request["charge_number"]
        batch = self.repository.find_by_charge_number(charge_number)

        if not batch:
            raise ProductionBatchNotFoundError(charge_number)

        # Validate that batch can be inspected
        if not self.transition_service.can_inspect(batch):
            raise InvalidStatusTransitionError(batch.status.value, "geprüft")

        # Create inspection result
        inspection_result = self.inspection_service.create_inspection_result(
            inspector_id=request["inspector_id"],
            passed=request["passed"],
            notes=request["notes"],
            score=request.get("score"),
            defects=request.get("defects"),
            inspection_date=request.get("inspection_date"),
        )

        # Perform inspection on batch
        batch.perform_quality_inspection(inspection_result)

        # Save to repository
        try:
            saved_batch = self.repository.save(batch)
        except Exception as e:
            raise RepositoryError(f"Failed to save production batch: {str(e)}")

        # Publish domain events
        events = saved_batch.get_domain_events()
        if events:
            self.event_publisher.publish(events)

        return saved_batch

    def _validate_request(self, request: Dict[str, Any]) -> None:
        """Validate the inspection request"""
        if not request:
            raise ValueError("Request cannot be empty")

        # Required fields
        required_fields = [
            "charge_number",
            "inspector_id",
            "passed",
            "notes",
        ]
        for field in required_fields:
            if field not in request:
                raise ValueError(f"{field} is required")

        # Validate inspection data using service
        is_valid, error_message = self.inspection_service.validate_inspection_request(
            inspector_id=request["inspector_id"],
            passed=request["passed"],
            notes=request["notes"],
            score=request.get("score"),
            defects=request.get("defects"),
        )

        if not is_valid:
            raise ValueError(error_message)
