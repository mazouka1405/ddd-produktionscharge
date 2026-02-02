import pytest
import re


class TestChargeNumber:
    """Unit tests for ChargeNumber value object"""

    def test_create_valid_charge_number(self):
        """Test creating a valid charge number succeeds"""
        from src.domain.value_objects.charge_number import ChargeNumber

        charge_number = ChargeNumber("PC-2026-001")

        assert charge_number.value == "PC-2026-001"
        assert str(charge_number) == "PC-2026-001"
        assert charge_number == ChargeNumber("PC-2026-001")
        assert hash(charge_number) == hash("PC-2026-001")

    def test_create_charge_number_with_different_formats(self):
        """Test creating charge numbers with valid different formats"""
        from src.domain.value_objects.charge_number import ChargeNumber

        # Test various valid formats
        valid_numbers = [
            "PC-2026-001",
            "BATCH-2026-12345",
            "CHG-2026-999",
            "PC-2026-001-A",
            "QC-2026-001-REV1",
        ]

        for number in valid_numbers:
            charge_number = ChargeNumber(number)
            assert charge_number.value == number

    def test_create_invalid_charge_number_empty(self):
        """Test creating empty charge number raises exception"""
        from src.domain.value_objects.charge_number import ChargeNumber

        with pytest.raises(ValueError, match="Charge number cannot be empty"):
            ChargeNumber("")

        with pytest.raises(ValueError, match="Charge number cannot be empty"):
            ChargeNumber(None)

    def test_create_invalid_charge_number_format(self):
        """Test creating charge number with invalid format raises exception"""
        from src.domain.value_objects.charge_number import ChargeNumber

        # Test invalid formats
        invalid_numbers = [
            "invalid",
            "123",
            "PC",
            "PC-001",
            "PC-2026",
            "PC-2026-",
            "PC--001",
            "PC-2026-001-",
            "PC-2026-001-REV-EXTRA",
        ]

        for number in invalid_numbers:
            with pytest.raises(ValueError, match="Invalid charge number format"):
                ChargeNumber(number)

    def test_charge_number_equality(self):
        """Test charge number equality comparison"""
        from src.domain.value_objects.charge_number import ChargeNumber

        charge1 = ChargeNumber("PC-2026-001")
        charge2 = ChargeNumber("PC-2026-001")
        charge3 = ChargeNumber("PC-2026-002")

        assert charge1 == charge2
        assert charge1 != charge3
        assert charge1 != "PC-2026-001"  # Different type
        assert charge1 != None

    def test_charge_number_hashable(self):
        """Test charge number can be used as dictionary key"""
        from src.domain.value_objects.charge_number import ChargeNumber

        charge1 = ChargeNumber("PC-2026-001")
        charge2 = ChargeNumber("PC-2026-001")

        # Can be used as dict key
        batch_dict = {charge1: "Batch data"}
        assert batch_dict[charge2] == "Batch data"  # Same key finds same value

        # Can be used in set
        charge_set = {charge1, charge2}
        assert len(charge_set) == 1  # Duplicates eliminated

    def test_charge_number_immutability(self):
        """Test charge number value object is immutable"""
        from src.domain.value_objects.charge_number import ChargeNumber

        charge = ChargeNumber("PC-2026-001")

        # Should not allow changing value
        with pytest.raises(AttributeError):
            charge.value = "PC-2026-002"

    def test_charge_number_validation_regex(self):
        """Test charge number validation follows correct regex pattern"""
        from src.domain.value_objects.charge_number import ChargeNumber

        # Valid patterns: PREFIX-YEAR-NUMBER-OPTIONAL_SUFFIX
        valid_patterns = [
            "PC-2026-001",
            "BATCH-2026-12345",
            "QC-2026-001-REV1",
            "TEST-2026-999-A",
        ]

        for pattern in valid_patterns:
            charge = ChargeNumber(pattern)
            assert charge.value == pattern

    def test_charge_number_business_rules(self):
        """Test charge number follows business rules"""
        from src.domain.value_objects.charge_number import ChargeNumber

        # Year should be reasonable
        with pytest.raises(ValueError, match="Invalid year"):
            ChargeNumber("PC-1800-001")  # Too old

        with pytest.raises(ValueError, match="Invalid year"):
            ChargeNumber("PC-2100-001")  # Too far in future

        # Numbers should be reasonable
        # Test very short sequence that passes regex but should fail business rule
        with pytest.raises(ValueError, match="Invalid sequence number"):
            ChargeNumber("PC-2026-000")  # All zeros not meaningful
