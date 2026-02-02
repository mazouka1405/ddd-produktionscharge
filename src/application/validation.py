# Additional validation and error handling for batch release operations
from src.domain.exceptions import InvalidStatusTransitionError


def validate_release_transition(current_status: str) -> None:
    """Validate if batch can be released"""
    valid_statuses = ["erstellt", "geprüft"]

    if current_status not in valid_statuses:
        raise InvalidStatusTransitionError(current_status, "freigegeben")
