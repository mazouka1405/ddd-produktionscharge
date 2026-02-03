from typing import List
from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.value_objects.charge_status import ChargeStatus


class ChargeStatusTransitionService:
    """Domain service for managing charge status transitions"""

    # Define allowed status transitions
    VALID_TRANSITIONS = {
        ChargeStatus.ERSTELLT: [
            ChargeStatus.FREIGEGEBEN,
            ChargeStatus.GESPERRT,
            ChargeStatus.ABGESCHLOSSEN,  # For exceptional cases
        ],
        ChargeStatus.FREIGEGEBEN: [
            ChargeStatus.GEPRÜFT,
            ChargeStatus.GESPERRT,
            ChargeStatus.ABGESCHLOSSEN,
        ],
        ChargeStatus.GEPRÜFT: [ChargeStatus.ABGESCHLOSSEN, ChargeStatus.GESPERRT],
        ChargeStatus.GESPERRT: [
            ChargeStatus.ABGESCHLOSSEN,
            # Could potentially unlock back to previous state in some cases
        ],
        ChargeStatus.ABGESCHLOSSEN: [
            # Terminal state - no transitions allowed
        ],
    }

    def can_transition_to(
        self, batch: Produktionscharge, new_status: ChargeStatus
    ) -> bool:
        """
        Check if a batch can transition from its current status to the new status

        Args:
            batch: The production batch
            new_status: The target status

        Returns:
            bool: True if transition is allowed, False otherwise
        """
        current_status = batch.status

        # Check if the transition is in the allowed list
        allowed_transitions = self.VALID_TRANSITIONS.get(current_status, [])
        return new_status in allowed_transitions

    def can_release(self, batch: Produktionscharge) -> bool:
        """
        Check if a batch can be released

        Args:
            batch: The production batch

        Returns:
            bool: True if batch can be released, False otherwise
        """
        return self.can_transition_to(batch, ChargeStatus.FREIGEGEBEN)

    def can_lock(self, batch: Produktionscharge) -> bool:
        """
        Check if a batch can be locked

        Args:
            batch: The production batch

        Returns:
            bool: True if batch can be locked, False otherwise
        """
        return self.can_transition_to(batch, ChargeStatus.GESPERRT)

    def can_complete(self, batch: Produktionscharge) -> bool:
        """
        Check if a batch can be completed

        Args:
            batch: The production batch

        Returns:
            bool: True if batch can be completed, False otherwise
        """
        return self.can_transition_to(batch, ChargeStatus.ABGESCHLOSSEN)

    def can_inspect(self, batch: Produktionscharge) -> bool:
        """
        Check if a batch can be inspected (marked as geprüft)

        Args:
            batch: The production batch

        Returns:
            bool: True if batch can be inspected, False otherwise
        """
        return self.can_transition_to(batch, ChargeStatus.GEPRÜFT)

    def get_allowed_transitions(self, batch: Produktionscharge) -> List[ChargeStatus]:
        """
        Get list of all allowed transitions from current status

        Args:
            batch: The production batch

        Returns:
            List[ChargeStatus]: List of allowed target statuses
        """
        current_status = batch.status
        return self.VALID_TRANSITIONS.get(current_status, []).copy()

    def is_terminal_state(self, status: ChargeStatus) -> bool:
        """
        Check if a status is terminal (no further transitions allowed)

        Args:
            status: The charge status to check

        Returns:
            bool: True if terminal, False otherwise
        """
        return len(self.VALID_TRANSITIONS.get(status, [])) == 0

    def get_transition_path(
        self, batch: Produktionscharge, target_status: ChargeStatus
    ) -> List[ChargeStatus]:
        """
        Get the path of status transitions required to reach target status

        Args:
            batch: The production batch
            target_status: The desired final status

        Returns:
            List[ChargeStatus]: List of statuses to transition through
        """
        current_status = batch.status

        if current_status == target_status:
            return []

        if target_status not in self.VALID_TRANSITIONS:
            raise ValueError(f"Invalid target status: {target_status}")

        # Simple path finding for direct transitions
        if target_status in self.get_allowed_transitions(batch):
            return [target_status]

        # For more complex scenarios, we could implement BFS path finding
        # For now, raise exception as most transitions should be direct
        raise ValueError(
            f"No direct transition path from {current_status} to {target_status}"
        )

    def validate_transition_for_business_rules(
        self,
        batch: Produktionscharge,
        target_status: ChargeStatus,
        additional_context: dict = None,
    ) -> tuple[bool, str]:
        """
        Validate transition against business rules beyond basic state machine

        Args:
            batch: The production batch
            target_status: The target status
            additional_context: Additional context for validation

        Returns:
            tuple[bool, str]: (is_valid, error_message)
        """
        # Check basic state machine transition
        if not self.can_transition_to(batch, target_status):
            return (
                False,
                f"Cannot transition from {batch.status.value} to {target_status.value}",
            )

        # Business rule validation based on target status
        if target_status == ChargeStatus.FREIGEGEBEN:
            if not hasattr(batch, "quantity") or batch.quantity <= 0:
                return False, "Batch must have positive quantity to be released"

        elif target_status == ChargeStatus.GEPRÜFT:
            if batch.status != ChargeStatus.FREIGEGEBEN:
                return False, "Batch must be released before inspection"

        elif target_status == ChargeStatus.ABGESCHLOSSEN:
            if batch.status == ChargeStatus.ERSTELLT:
                return False, "Batch must be released or inspected before completion"

        elif target_status == ChargeStatus.GESPERRT:
            # Locking should generally be allowed from most states
            if batch.status == ChargeStatus.ABGESCHLOSSEN:
                return False, "Cannot lock completed batch"

        return True, ""

    def get_status_transition_summary(self) -> dict:
        """
        Get a summary of all possible status transitions

        Returns:
            dict: Summary of transitions by status
        """
        summary = {}
        for status, transitions in self.VALID_TRANSITIONS.items():
            summary[status.value] = {
                "allowed_transitions": [t.value for t in transitions],
                "is_terminal": self.is_terminal_state(status),
                "can_release": ChargeStatus.FREIGEGEBEN in transitions,
                "can_lock": ChargeStatus.GESPERRT in transitions,
                "can_complete": ChargeStatus.ABGESCHLOSSEN in transitions,
                "can_inspect": ChargeStatus.GEPRÜFT in transitions,
            }

        return summary
