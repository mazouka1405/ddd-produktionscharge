"""Domain exceptions for Produktionscharge bounded context"""


class DuplicateChargeNumberError(Exception):
    """Raised when attempting to create a batch with duplicate charge number"""

    def __init__(self, charge_number: str):
        self.charge_number = charge_number
        super().__init__(f"Duplicate charge number: {charge_number}")


class RepositoryError(Exception):
    """Base class for repository-related errors"""

    pass


class ProductionBatchNotFoundError(Exception):
    """Raised when production batch is not found"""

    def __init__(self, charge_id: str):
        self.charge_id = charge_id
        super().__init__(f"Production batch not found: {charge_id}")


class InvalidStatusTransitionError(Exception):
    """Raised when attempting invalid status transition"""

    def __init__(self, current_status: str, target_status: str):
        self.current_status = current_status
        self.target_status = target_status
        super().__init__(
            f"Invalid status transition: {current_status} -> {target_status}"
        )


class QualityInspectionNotFoundError(Exception):
    """Raised when quality inspection is not found"""

    pass


class InvalidStatusTransitionError(ValueError):
    """Raised when attempting invalid status transition"""

    def __init__(self, current_status: str, target_status: str):
        self.current_status = current_status
        self.target_status = target_status
        super().__init__(
            f"Invalid status transition: {current_status} -> {target_status}"
        )
