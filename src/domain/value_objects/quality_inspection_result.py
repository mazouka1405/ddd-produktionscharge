from datetime import datetime
from typing import List, Optional


class QualityInspectionResult:
    """Value object for quality inspection results with validation"""

    def __init__(
        self,
        passed: bool,
        inspector_id: str,
        inspection_date: datetime,
        notes: str,
        score: Optional[int] = None,
        defects: Optional[List[str]] = None,
    ):
        self._validate_inspector_id(inspector_id)
        self._validate_score(passed, score)
        self._validate_defects(passed, defects)
        self._validate_notes(notes)

        self._passed = passed
        self._inspector_id = inspector_id.strip()
        self._inspection_date = inspection_date
        self._notes = notes.strip()
        self._score = score
        self._defects = defects or []

    @classmethod
    def create_passed(
        cls,
        inspector_id: str,
        notes: str,
        score: Optional[int] = None,
        inspection_date: Optional[datetime] = None,
    ) -> "QualityInspectionResult":
        """Create a passed inspection result"""
        return cls(
            passed=True,
            inspector_id=inspector_id,
            inspection_date=inspection_date or datetime.now(),
            notes=notes,
            score=score,
        )

    @classmethod
    def create_failed(
        cls,
        inspector_id: str,
        score: int,
        defects: list[str],
        notes: str,
        inspection_date: Optional[datetime] = None,
    ) -> "QualityInspectionResult":
        """Create a failed inspection result"""
        return cls(
            passed=False,
            inspector_id=inspector_id,
            inspection_date=inspection_date or datetime.now(),
            notes=notes,
            score=score,
            defects=defects,
        )

    def _validate_inspector_id(self, inspector_id: str) -> None:
        """Validate inspector ID"""
        if not inspector_id or not inspector_id.strip():
            raise ValueError("Inspector ID cannot be empty")

    def _validate_score(self, passed: bool, score: Optional[int]) -> None:
        """Validate quality score"""
        if score is not None:
            if not (0 <= score <= 100):
                raise ValueError("Score must be between 0 and 100")

        # Business rules for score ranges
        if not passed and score is None:
            raise ValueError("Score is required for failed inspection")

        if passed and score is not None and score < 80:
            raise ValueError("Passed inspection score must be 80 or above")

        if not passed and score is not None and score > 80:
            raise ValueError("Failed inspection score must be 80 or below")

    def _validate_defects(self, passed: bool, defects: Optional[list[str]]) -> None:
        """Validate defects list"""
        if not passed:
            if not defects:
                raise ValueError("Defects are required for failed inspection")

            if not defects:  # Empty list
                raise ValueError("Defects are required for failed inspection")

            for defect in defects:
                if not defect or not defect.strip():
                    raise ValueError("Defect descriptions cannot be empty")

    def _validate_notes(self, notes: str) -> None:
        """Validate inspection notes"""
        if not notes or not notes.strip():
            raise ValueError("Inspection notes cannot be empty")

    @property
    def passed(self) -> bool:
        """Get inspection result (passed/failed)"""
        return self._passed

    @property
    def inspector_id(self) -> str:
        """Get inspector ID"""
        return self._inspector_id

    @property
    def inspection_date(self) -> datetime:
        """Get inspection date"""
        return self._inspection_date

    @property
    def notes(self) -> str:
        """Get inspection notes"""
        return self._notes

    @property
    def score(self) -> Optional[int]:
        """Get quality score (0-100)"""
        return self._score

    @property
    def defects(self) -> list[str]:
        """Get list of defects (empty for passed inspections)"""
        return self._defects.copy()

    def __str__(self) -> str:
        """String representation"""
        status = "PASSED" if self._passed else "FAILED"
        score_str = f" (Score: {self._score})" if self._score is not None else ""
        return f"QualityInspectionResult[{status}] by {self._inspector_id}{score_str}"

    def __repr__(self) -> str:
        """Official representation"""
        return f"QualityInspectionResult(passed={self._passed}, inspector_id='{self._inspector_id}')"

    def __eq__(self, other: object) -> bool:
        """Equality comparison"""
        if not isinstance(other, QualityInspectionResult):
            return False

        return (
            self._passed == other._passed
            and self._inspector_id == other._inspector_id
            and self._inspection_date == other._inspection_date
            and self._notes == other._notes
            and self._score == other._score
            and self._defects == other._defects
        )

    def __hash__(self) -> int:
        """Hash for dictionary/set usage"""
        return hash(
            (
                self._passed,
                self._inspector_id,
                self._inspection_date,
                self._notes,
                self._score,
                tuple(self._defects),
            )
        )
