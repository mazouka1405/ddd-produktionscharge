import uuid
from datetime import datetime
from typing import Optional

from src.domain.events.produktionscharge_events import ProduktionschargeFreigegeben
from src.domain.value_objects.charge_status import ChargeStatus


class Produktionscharge:
    """Production batch aggregate root with status machine and domain events"""

    def __init__(
        self,
        id: str,
        charge_number: str,
        product_name: str,
        quantity: int,
        production_line: str,
    ):
        self.id = id
        self.charge_number = charge_number
        self.product_name = product_name
        self.quantity = quantity
        self.production_line = production_line
        self.status = ChargeStatus.ERSTELLT
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
        self.released_at: Optional[datetime] = None
        self.released_by: Optional[str] = None
        self._domain_events: list[object] = []

    @classmethod
    def create(
        cls, charge_number: str, product_name: str, quantity: int, production_line: str
    ) -> "Produktionscharge":
        """Factory method to create new production batch"""
        return cls(
            id=str(uuid.uuid4()),
            charge_number=charge_number,
            product_name=product_name,
            quantity=quantity,
            production_line=production_line,
        )

    def release(self, released_by: str, released_at: Optional[datetime] = None) -> None:
        """Release production batch - changes status to FREIGEGEBEN"""
        # Validate business rules
        if not released_by or not released_by.strip():
            raise ValueError("released_by is required and cannot be empty")

        if self.status == ChargeStatus.FREIGEGEBEN:
            raise ValueError("Batch already released")

        if self.status == ChargeStatus.ABGESCHLOSSEN:
            raise ValueError("Completed batch cannot be released")

        if self.status == ChargeStatus.GESPERRT:
            raise ValueError("locked batch cannot be released")

        # Only allow release from ERSTELLT status
        if self.status != ChargeStatus.ERSTELLT:
            raise ValueError(
                f"Batch with status {self.status.value} cannot be released"
            )

        # Update state
        self.status = ChargeStatus.FREIGEGEBEN
        self.released_by = released_by
        self.released_at = released_at or datetime.now()
        self.updated_at = datetime.now()

        # Generate domain event
        event = ProduktionschargeFreigegeben(
            aggregate_id=self.id,
            charge_number=self.charge_number,
            released_by=released_by,
            released_at=self.released_at,
        )
        self._domain_events.append(event)

    def get_domain_events(self) -> list[object]:
        """Get all pending domain events"""
        return self._domain_events.copy()

    def clear_domain_events(self) -> None:
        """Clear all pending domain events"""
        self._domain_events.clear()

    # Allow status manipulation for testing (in real implementation, this would be done through proper methods)
    def _set_status_for_testing(self, status: ChargeStatus) -> None:
        """Helper method for testing - allows setting status directly"""
        self.status = status
        self.updated_at = datetime.now()

    @property
    def _status(self) -> ChargeStatus:
        """Property to allow _status assignment in tests"""
        return self.status

    @_status.setter
    def _status(self, value: ChargeStatus) -> None:
        """Setter to allow _status assignment in tests"""
        self.status = value
        self.updated_at = datetime.now()
