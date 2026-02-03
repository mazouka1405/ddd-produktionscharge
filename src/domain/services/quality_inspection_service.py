from datetime import datetime
from typing import Optional

from src.domain.value_objects.quality_inspection_result import QualityInspectionResult


class QualityInspectionService:
    """Domain service for quality inspection operations"""

    def create_inspection_result(
        self,
        inspector_id: str,
        passed: bool,
        notes: str,
        score: Optional[int] = None,
        defects: Optional[list[str]] = None,
        inspection_date: Optional[datetime] = None,
    ) -> QualityInspectionResult:
        """Create a quality inspection result with validation"""

        if passed:
            return QualityInspectionResult.create_passed(
                inspector_id=inspector_id,
                notes=notes,
                score=score,
                inspection_date=inspection_date,
            )
        else:
            if score is None:
                score = 0  # Default score for failed inspection

            if defects is None:
                defects = ["General quality issues"]

            return QualityInspectionResult.create_failed(
                inspector_id=inspector_id,
                score=score,
                defects=defects,
                notes=notes,
                inspection_date=inspection_date,
            )

    def validate_inspection_request(
        self,
        inspector_id: str,
        passed: bool,
        notes: str,
        score: Optional[int] = None,
        defects: Optional[list[str]] = None,
    ) -> tuple[bool, str]:
        """Validate inspection request data"""

        # Validate inspector ID
        if not inspector_id or not inspector_id.strip():
            return False, "Inspector ID cannot be empty"

        # Validate notes
        if not notes or not notes.strip():
            return False, "Inspection notes cannot be empty"

        # Validate score
        if score is not None:
            if not (0 <= score <= 100):
                return False, "Score must be between 0 and 100"

        # Validate defects for failed inspections
        if not passed:
            if not defects or not defects:
                return False, "Defects are required for failed inspection"

            for defect in defects:
                if not defect or not defect.strip():
                    return False, "Defect descriptions cannot be empty"

        return True, ""

    def calculate_quality_score(self, defects: list[str], base_score: int = 100) -> int:
        """Calculate quality score based on defects"""
        if not defects:
            return base_score

        # Simple scoring: subtract 10 points per defect, minimum 0
        score = base_score - (len(defects) * 10)
        return max(0, score)

    def determine_pass_fail(self, score: int, passing_threshold: int = 80) -> bool:
        """Determine if inspection passes based on score"""
        return score >= passing_threshold

    def generate_inspection_summary(
        self, inspection_result: QualityInspectionResult
    ) -> dict:
        """Generate a summary of inspection results"""
        return {
            "status": "PASSED" if inspection_result.passed else "FAILED",
            "inspector_id": inspection_result.inspector_id,
            "inspection_date": inspection_result.inspection_date.isoformat(),
            "score": inspection_result.score,
            "notes": inspection_result.notes,
            "defects_count": len(inspection_result.defects),
            "defects": inspection_result.defects,
        }
