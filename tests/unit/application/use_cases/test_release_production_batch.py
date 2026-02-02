import pytest
from unittest.mock import Mock


class TestReleaseProductionBatch:
    """Unit tests for ReleaseProductionBatch use case"""

    def test_release_production_batch_success(self):
        """Test successful production batch release"""
        from src.application.use_cases.release_production_batch import (
            ReleaseProductionBatch,
        )
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = ReleaseProductionBatch(mock_repository, mock_event_publisher)

        # Create a batch in "erstellt" status
        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        mock_repository.find_by_charge_number.return_value = batch

        request = {
            "charge_number": "PC-2026-001",
            "released_by": "production_manager_001",
        }

        # Act
        result = use_case.execute(request)

        # Configure mock to return the batch object
        mock_repository.save.return_value = batch

        # Assert
        assert result.status == ChargeStatus.FREIGEGEBEN
        assert result.released_by == "production_manager_001"
        assert result.released_at is not None

        mock_repository.find_by_charge_number.assert_called_once_with("PC-2026-001")
        mock_repository.save.assert_called_once_with(batch)

    def test_release_production_batch_not_found(self):
        """Test releasing non-existent production batch"""
        from src.application.use_cases.release_production_batch import (
            ReleaseProductionBatch,
        )
        from src.domain.exceptions import ProductionBatchNotFoundError

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = ReleaseProductionBatch(mock_repository, mock_event_publisher)

        mock_repository.find_by_charge_number.return_value = None

        request = {
            "charge_number": "PC-2026-999",
            "released_by": "production_manager_001",
        }

        # Act & Assert
        with pytest.raises(ProductionBatchNotFoundError):
            use_case.execute(request)

        mock_repository.save.assert_not_called()

    def test_release_production_batch_invalid_status(self):
        """Test releasing batch with invalid status"""
        from src.application.use_cases.release_production_batch import (
            ReleaseProductionBatch,
        )
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus
        from src.domain.exceptions import InvalidStatusTransitionError

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = ReleaseProductionBatch(mock_repository, mock_event_publisher)

        # Create a batch already released
        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        batch._set_status_for_testing(ChargeStatus.FREIGEGEBEN)
        mock_repository.find_by_charge_number.return_value = batch

        request = {
            "charge_number": "PC-2026-001",
            "released_by": "production_manager_001",
        }

        # Act & Assert
        with pytest.raises(InvalidStatusTransitionError):
            use_case.execute(request)

        mock_repository.save.assert_not_called()

    def test_release_production_batch_missing_fields(self):
        """Test release with missing required fields"""
        from src.application.use_cases.release_production_batch import (
            ReleaseProductionBatch,
        )

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = ReleaseProductionBatch(mock_repository, mock_event_publisher)

        # Test missing charge_number
        request_missing_charge = {"released_by": "production_manager_001"}

        with pytest.raises(ValueError, match="charge_number.*required"):
            use_case.execute(request_missing_charge)

        # Test missing released_by
        request_missing_user = {"charge_number": "PC-2026-001"}

        with pytest.raises(ValueError, match="released_by.*required"):
            use_case.execute(request_missing_user)

    def test_release_production_batch_empty_fields(self):
        """Test release with empty string fields"""
        from src.application.use_cases.release_production_batch import (
            ReleaseProductionBatch,
        )

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = ReleaseProductionBatch(mock_repository, mock_event_publisher)

        # Empty charge number
        request_empty_charge = {
            "charge_number": "",
            "released_by": "production_manager_001",
        }

        with pytest.raises(ValueError, match="charge_number.*empty"):
            use_case.execute(request_empty_charge)

        # Empty released_by
        request_empty_user = {"charge_number": "PC-2026-001", "released_by": ""}

        with pytest.raises(ValueError, match="released_by.*empty"):
            use_case.execute(request_empty_user)

    def test_release_production_batch_publishes_events(self):
        """Test that successful batch release publishes domain events"""
        from src.application.use_cases.release_production_batch import (
            ReleaseProductionBatch,
        )
        from src.domain.entities.produktionscharge import Produktionscharge

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = ReleaseProductionBatch(mock_repository, mock_event_publisher)

        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        mock_repository.find_by_charge_number.return_value = batch

        # Mock events
        events = [Mock()]
        type(batch).get_domain_events.return_value = events

        request = {
            "charge_number": "PC-2026-001",
            "released_by": "production_manager_001",
        }

        # Act
        use_case.execute(request)

        # Assert
        mock_event_publisher.publish.assert_called_once_with(events)

    def test_release_production_batch_repository_error_handling(self):
        """Test handling of repository errors during batch release"""
        from src.application.use_cases.release_production_batch import (
            ReleaseProductionBatch,
        )
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.exceptions import RepositoryError

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = ReleaseProductionBatch(mock_repository, mock_event_publisher)

        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.side_effect = RepositoryError("Database connection failed")

        request = {
            "charge_number": "PC-2026-001",
            "released_by": "production_manager_001",
        }

        # Act & Assert
        with pytest.raises(RepositoryError):
            use_case.execute(request)

        # Should not publish events if repository fails
        mock_event_publisher.publish.assert_not_called()
