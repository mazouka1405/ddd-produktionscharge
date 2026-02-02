import pytest
from datetime import datetime


class TestQualityInspectionResult:
    """Unit tests for QualityInspectionResult value object"""

    def test_create_valid_passed_inspection(self):
        """Test creating a valid passed inspection result"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        result = QualityInspectionResult.create_passed(
            inspector_id="QC-001", notes="All quality checks passed"
        )

        assert result.passed is True
        assert result.inspector_id == "QC-001"
        assert result.notes == "All quality checks passed"
        assert result.inspection_date is not None
        assert result.score is None
        assert result.defects == []

    def test_create_valid_failed_inspection(self):
        """Test creating a valid failed inspection result"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        defects = ["Surface scratch", "Dimensional error"]
        result = QualityInspectionResult.create_failed(
            inspector_id="QC-002",
            score=65,
            defects=defects,
            notes="Quality issues found",
        )

        assert result.passed is False
        assert result.inspector_id == "QC-002"
        assert result.score == 65
        assert result.defects == defects
        assert result.notes == "Quality issues found"
        assert result.inspection_date is not None

    def test_create_inspection_with_custom_date(self):
        """Test creating inspection with custom inspection date"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        custom_date = datetime(2026, 1, 15, 10, 30)
        result = QualityInspectionResult.create_passed(
            inspector_id="QC-003", notes="Inspection OK", inspection_date=custom_date
        )

        assert result.inspection_date == custom_date

    def test_create_inspection_with_score(self):
        """Test creating inspection with quality score"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        # Passed with score
        result = QualityInspectionResult.create_passed(
            inspector_id="QC-004", score=95, notes="Excellent quality"
        )

        assert result.passed is True
        assert result.score == 95

    def test_create_inspection_invalid_inspector_id(self):
        """Test creating inspection with invalid inspector ID raises exception"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        with pytest.raises(ValueError, match="Inspector ID cannot be empty"):
            QualityInspectionResult.create_passed("", "Test notes")

        with pytest.raises(ValueError, match="Inspector ID cannot be empty"):
            QualityInspectionResult.create_passed(None, "Test notes")

        with pytest.raises(ValueError, match="Inspector ID cannot be empty"):
            QualityInspectionResult.create_passed("   ", "Test notes")

    def test_create_inspection_invalid_score_range(self):
        """Test creating inspection with invalid score raises exception"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        # Score too low
        with pytest.raises(ValueError, match="Score must be between 0 and 100"):
            QualityInspectionResult.create_passed("QC-001", score=-5, notes="Test")

        with pytest.raises(ValueError, match="Score must be between 0 and 100"):
            QualityInspectionResult.create_failed(
                "QC-001", 150, defects=["Defect"], notes="Test"
            )

    def test_create_inspection_invalid_defects(self):
        """Test creating failed inspection with invalid defects raises exception"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        # Failed inspection requires defects
        with pytest.raises(
            ValueError, match="Defects are required for failed inspection"
        ):
            QualityInspectionResult.create_failed(
                "QC-001", 80, defects=[], notes="Test"
            )

        with pytest.raises(
            ValueError, match="Defects are required for failed inspection"
        ):
            QualityInspectionResult.create_failed(
                "QC-001", 80, defects=None, notes="Test"
            )

        # Empty defect descriptions
        with pytest.raises(ValueError, match="Defect descriptions cannot be empty"):
            QualityInspectionResult.create_failed(
                "QC-001", 80, defects=["", "Valid defect"], notes="Test"
            )

        with pytest.raises(ValueError, match="Defect descriptions cannot be empty"):
            QualityInspectionResult.create_failed(
                "QC-001", 80, defects=["   "], notes="Test"
            )

    def test_inspection_equality(self):
        """Test inspection result equality comparison"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        date = datetime(2026, 1, 15, 10, 30)

        result1 = QualityInspectionResult.create_passed(
            "QC-001", notes="OK", inspection_date=date
        )
        result2 = QualityInspectionResult.create_passed(
            "QC-001", notes="OK", inspection_date=date
        )
        result3 = QualityInspectionResult.create_passed(
            "QC-001", notes="Different", inspection_date=date
        )

        assert result1 == result2
        assert result1 != result3
        assert result1 != "QC-001"
        assert result1 != None

    def test_inspection_hashable(self):
        """Test inspection result can be used as dictionary key"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        date = datetime(2026, 1, 15, 10, 30)
        result = QualityInspectionResult.create_passed(
            "QC-001", notes="OK", inspection_date=date
        )

        # Can be used as dict key
        inspection_dict = {result: "Inspection data"}
        assert inspection_dict[result] == "Inspection data"

        # Can be used in set
        inspection_set = {result, result}
        assert len(inspection_set) == 1

    def test_inspection_business_rules(self):
        """Test inspection follows business rules"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        # Failed inspection must have score <= 80
        with pytest.raises(
            ValueError, match="Failed inspection score must be 80 or below"
        ):
            QualityInspectionResult.create_failed(
                "QC-001", 85, defects=["Defect"], notes="Test"
            )

        # Passed inspection should have score >= 80
        with pytest.raises(
            ValueError, match="Passed inspection score must be 80 or above"
        ):
            QualityInspectionResult.create_passed("QC-001", score=75, notes="Test")

        # Inspection score boundary conditions
        result_pass = QualityInspectionResult.create_passed(
            "QC-001", score=80, notes="Test"
        )
        result_fail = QualityInspectionResult.create_failed(
            "QC-001", 80, defects=["Minor defect"], notes="Test"
        )

        assert result_pass.passed is True
        assert result_fail.passed is False

    def test_inspection_string_representation(self):
        """Test inspection string representation"""
        from src.domain.value_objects.quality_inspection_result import (
            QualityInspectionResult,
        )

        result = QualityInspectionResult.create_passed(
            "QC-001", score=95, notes="Excellent"
        )

        str_repr = str(result)
        assert "QC-001" in str_repr
        assert "95" in str_repr
        assert "PASSED" in str_repr

        failed = QualityInspectionResult.create_failed(
            "QC-002", 65, defects=["Scratch"], notes="Failed"
        )
        failed_str = str(failed)
        assert "QC-002" in failed_str
        assert "65" in failed_str
        assert "FAILED" in failed_str
