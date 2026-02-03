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

        # Lock-related fields
        self.locked_by: Optional[str] = None
        self.lock_reason: Optional[str] = None
        self.locked_at: Optional[datetime] = None

        # Completion-related fields
        self.completed_by: Optional[str] = None
        self.completion_notes: Optional[str] = None
        self.completed_at: Optional[datetime] = None
        self.archive_location: Optional[str] = None
        self.archive_date: Optional[datetime] = None

        # Quality inspection fields
        self.inspection_result: Optional[dict] = None
        self.inspector: Optional[str] = None
        self.inspection_date: Optional[datetime] = None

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

    def lock(
        self, locked_by: str, lock_reason: str, locked_at: Optional[datetime] = None
    ) -> None:
        """Lock production batch - changes status to GESPERRT"""
        # Validate business rules
        if not locked_by or not locked_by.strip():
            raise ValueError("locked_by is required and cannot be empty")

        if not lock_reason or not lock_reason.strip():
            raise ValueError("lock_reason is required and cannot be empty")

        if self.status == ChargeStatus.GESPERRT:
            raise ValueError("Batch already locked")

        if self.status == ChargeStatus.ABGESCHLOSSEN:
            raise ValueError("Completed batch cannot be locked")

        # Only allow lock from ERSTELLT, FREIGEGEBEN, or GEPRÜFT statuses
        if self.status not in [
            ChargeStatus.ERSTELLT,
            ChargeStatus.FREIGEGEBEN,
            ChargeStatus.GEPRÜFT,
        ]:
            raise ValueError(f"Batch with status {self.status.value} cannot be locked")

        # Update state
        self.status = ChargeStatus.GESPERRT
        self.locked_by = locked_by
        self.lock_reason = lock_reason
        self.locked_at = locked_at or datetime.now()
        self.updated_at = datetime.now()

    def complete(
        self,
        completed_by: str,
        completion_notes: str,
        completed_at: Optional[datetime] = None,
        archive_location: Optional[str] = None,
        archive_date: Optional[datetime] = None,
    ) -> None:
        """Complete production batch - changes status to ABGESCHLOSSEN"""
        # Validate business rules
        if not completed_by or not completed_by.strip():
            raise ValueError("completed_by is required and cannot be empty")

        if not completion_notes or not completion_notes.strip():
            raise ValueError("completion_notes is required and cannot be empty")

        if self.status == ChargeStatus.ABGESCHLOSSEN:
            raise ValueError("Batch already completed")

        if self.status == ChargeStatus.GESPERRT:
            raise ValueError("Locked batch cannot be completed")

        # Only allow completion from FREIGEGEBEN or GEPRÜFT statuses
        if self.status not in [ChargeStatus.FREIGEGEBEN, ChargeStatus.GEPRÜFT]:
            raise ValueError(
                f"Batch with status {self.status.value} cannot be completed"
            )

        # Update state
        self.status = ChargeStatus.ABGESCHLOSSEN
        self.completed_by = completed_by
        self.completion_notes = completion_notes
        self.completed_at = completed_at or datetime.now()
        self.archive_location = archive_location
        self.archive_date = archive_date or datetime.now() if archive_location else None
        self.updated_at = datetime.now()

    def perform_quality_inspection(
        self,
        inspection_result: dict,
        inspector: str,
        inspection_date: Optional[datetime] = None,
    ) -> None:
        """Perform quality inspection - changes status to GEPRÜFT"""
        # Validate business rules
        if not inspector or not inspector.strip():
            raise ValueError("inspector is required and cannot be empty")

        if self.status == ChargeStatus.GEPRÜFT:
            raise ValueError("Quality inspection already performed")

        if self.status == ChargeStatus.ABGESCHLOSSEN:
            raise ValueError("Completed batch cannot be inspected")

        if self.status == ChargeStatus.GESPERRT:
            raise ValueError("Locked batch cannot be inspected")

        # Only allow inspection from FREIGEGEBEN status
        if self.status != ChargeStatus.FREIGEGEBEN:
            raise ValueError(
                f"Batch with status {self.status.value} cannot be inspected"
            )

        # Update state
        self.status = ChargeStatus.GEPRÜFT
        self.inspection_result = inspection_result
        self.inspector = inspector
        self.inspection_date = inspection_date or datetime.now()
        self.updated_at = datetime.now()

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
