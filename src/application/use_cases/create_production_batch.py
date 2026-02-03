from typing import Dict, Any

from src.application.interfaces.repositories import ProduktionschargeRepository
from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.value_objects.charge_number import ChargeNumber
from src.domain.exceptions import DuplicateChargeNumberError, RepositoryError
from src.infrastructure.batch_logging import BatchOperationLogger
from src.infrastructure.batch_logging import BatchOperationLogger


class CreateProductionBatch:
    """Use case for creating new production batches"""

    def __init__(self, repository: ProduktionschargeRepository, event_publisher=None):
        self.repository = repository
        self.event_publisher = event_publisher

    def execute(self, request: Dict[str, Any]) -> Produktionscharge:
        """Execute the create production batch use case"""

        # Validate request data
        self._validate_request(request)

        # Check for duplicate charge number
        charge_number_str = request["charge_number"]
        if self.repository.exists_by_charge_number(charge_number_str):
            raise DuplicateChargeNumberError(charge_number_str)

        # Create charge number value object
        charge_number = ChargeNumber(charge_number_str)

        # Create production batch aggregate
        batch = Produktionscharge.create(
            charge_number=str(charge_number),
            product_name=request["product_name"],
            quantity=request["quantity"],
            production_line=request["production_line"],
        )

        # Save to repository
        try:
            saved_batch = self.repository.save(batch)
        except Exception as e:
            raise RepositoryError(f"Failed to save production batch: {str(e)}")

        # Publish domain events
        events = saved_batch.get_domain_events()
        if events and self.event_publisher is not None:
            self.event_publisher.publish(events)

        return saved_batch

    def _validate_request(self, request: Dict[str, Any]) -> None:
        """Validate the create batch request"""
        if not request:
            raise ValueError("Request cannot be empty")

        # Required fields
        required_fields = [
            "charge_number",
            "product_name",
            "quantity",
            "production_line",
        ]
        for field in required_fields:
            if field not in request:
                raise ValueError(f"{field} is required")

        # Validate charge number format
        try:
            ChargeNumber(request["charge_number"])
        except ValueError as e:
            raise ValueError(f"Invalid charge number: {str(e)}")

        # Validate product name
        product_name = request["product_name"]
        if not product_name or not product_name.strip():
            raise ValueError("product_name cannot be empty")

        # Validate quantity
        quantity = request["quantity"]
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("quantity must be a positive integer")

        # Validate production line
        production_line = request["production_line"]
        if not production_line or not production_line.strip():
            raise ValueError("production_line cannot be empty")

        # Validate field lengths
        if len(product_name) > 200:
            raise ValueError("product_name cannot exceed 200 characters")

        if len(production_line) > 100:
            raise ValueError("production_line cannot exceed 100 characters")
