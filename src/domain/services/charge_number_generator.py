from typing import Optional

from src.domain.value_objects.charge_number import ChargeNumber
from src.domain.value_objects.charge_status import ChargeStatus


class ChargeNumberGenerator:
    """Domain service for generating production batch charge numbers"""

    def __init__(self, current_year: Optional[int] = None):
        self.current_year = current_year or self._get_current_year()

    def generate_next(self, prefix: str = "PC") -> ChargeNumber:
        """Generate the next charge number with given prefix"""
        # Generate sequence number (simplified - in real app would check last used)
        sequence = self._get_next_sequence()

        # Format: PREFIX-YEAR-SEQUENCE
        charge_number_str = f"{prefix}-{self.current_year}-{sequence:03d}"

        return ChargeNumber(charge_number_str)

    def generate_for_year(self, year: int, prefix: str = "PC") -> ChargeNumber:
        """Generate charge number for specific year"""
        if year < 2000 or year > self.current_year + 5:
            raise ValueError(f"Invalid year: {year}")

        sequence = self._get_next_sequence()
        charge_number_str = f"{prefix}-{year}-{sequence:03d}"

        return ChargeNumber(charge_number_str)

    def _get_current_year(self) -> int:
        """Get current year (extracted for testability)"""
        from datetime import datetime

        return datetime.now().year

    def _get_next_sequence(self) -> int:
        """Get next sequence number (simplified - would check database in real app)"""
        # In a real implementation, this would query the repository
        # for the last used sequence number for the year
        return 1  # Simplified for this example
