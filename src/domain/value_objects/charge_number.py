import re
from datetime import datetime


class ChargeNumber:
    """Value object for production batch charge numbers with validation"""

    # Format: PREFIX-YEAR-NUMBER-OPTIONAL_SUFFIX
    # Examples: PC-2026-001, PC-2026-001-REV1
    _PATTERN = re.compile(r"^[A-Z]+-\d{4}-\d{3,6}(-[A-Z0-9]+)?$")

    def __init__(self, value: str):
        if value is None or not value or not value.strip():
            raise ValueError("Charge number cannot be empty")

        value = value.strip().upper()

        if not self._PATTERN.match(value):
            raise ValueError(
                "Invalid charge number format. Expected: PREFIX-YEAR-NUMBER"
            )

        # Additional business rule validation
        self._validate_business_rules(value)

        self._value = value

    def _validate_business_rules(self, value: str) -> None:
        """Validate business rules for charge number"""
        try:
            parts = value.split("-")
            year = int(parts[1])

            # Validate year is reasonable
            current_year = datetime.now().year
            if year < 2000 or year > current_year + 5:
                raise ValueError(f"Invalid year: {year}")

            # Validate sequence number - should be padded with zeros but that's OK
            if len(parts[2]) < 3 or len(parts[2]) > 6:
                raise ValueError(f"Invalid sequence number length: {parts[2]}")

            # Reject all zeros - not meaningful sequence
            if set(parts[2]) == {"0"}:
                raise ValueError(f"Invalid sequence number: {parts[2]}")

        except (IndexError, ValueError) as e:
            if "Invalid year" in str(e) or "Invalid sequence" in str(e):
                raise
            raise ValueError("Invalid charge number format")

    @property
    def value(self) -> str:
        """Get the charge number value"""
        return self._value

    @property
    def prefix(self) -> str:
        """Get the prefix part of charge number"""
        return self._value.split("-")[0]

    @property
    def year(self) -> int:
        """Get the year part of charge number"""
        return int(self._value.split("-")[1])

    @property
    def sequence(self) -> str:
        """Get the sequence part of charge number"""
        return self._value.split("-")[2].split("-")[0]

    @property
    def suffix(self) -> str | None:
        """Get optional suffix part of charge number"""
        parts = self._value.split("-")
        return parts[3] if len(parts) > 3 else None

    def __str__(self) -> str:
        """String representation"""
        return self._value

    def __repr__(self) -> str:
        """Official representation"""
        return f"ChargeNumber('{self._value}')"

    def __eq__(self, other: object) -> bool:
        """Equality comparison"""
        if not isinstance(other, ChargeNumber):
            return False
        return self._value == other._value

    def __hash__(self) -> int:
        """Hash for dictionary/set usage"""
        return hash(self._value)

    def __lt__(self, other: "ChargeNumber") -> bool:
        """Less than comparison for sorting"""
        if not isinstance(other, ChargeNumber):
            return NotImplemented

        # Sort by year, then by sequence
        if self.year != other.year:
            return self.year < other.year

        # Compare sequences numerically
        return int(self.sequence) < int(other.sequence)

    def __le__(self, other: "ChargeNumber") -> bool:
        """Less than or equal comparison"""
        return self == other or self < other
