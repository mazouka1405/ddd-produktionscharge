import pytest
from unittest.mock import Mock, patch


class TestCreateProductionBatch:
    """Unit tests for CreateProductionBatch use case"""

    def test_create_production_batch_success(self):
        """Test successful production batch creation"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )
        from src.domain.value_objects.charge_number import ChargeNumber

        # Arrange
        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        request = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        mock_repository.exists_by_charge_number.return_value = False

        expected_batch = Mock()
        expected_batch.get_domain_events.return_value = [Mock()]
        mock_repository.save.return_value = expected_batch

        # Act
        result = use_case.execute(request)

        # Assert
        assert result == expected_batch
        mock_repository.save.assert_called_once()

        # Verify batch was created with correct data
        saved_batch = mock_repository.save.call_args[0][0]
        assert str(saved_batch.charge_number) == "PC-2026-001"
        assert saved_batch.product_name == "Test Product"
        assert saved_batch.quantity == 1000
        assert saved_batch.production_line == "Line-A1"
        assert saved_batch.status.value == "erstellt"

    def test_create_production_batch_invalid_charge_number(self):
        """Test production batch creation with invalid charge number"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )

        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        request = {
            "charge_number": "INVALID",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid charge number"):
            use_case.execute(request)

        mock_repository.save.assert_not_called()

    def test_create_production_batch_missing_required_fields(self):
        """Test production batch creation with missing required fields"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )

        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        # Test missing charge_number
        request_missing_charge = {
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        with pytest.raises(ValueError, match="charge_number.*required"):
            use_case.execute(request_missing_charge)

        # Test missing product_name
        request_missing_product = {
            "charge_number": "PC-2026-001",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        with pytest.raises(ValueError, match="product_name.*required"):
            use_case.execute(request_missing_product)

        # Test missing quantity
        request_missing_quantity = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "production_line": "Line-A1",
        }

        with pytest.raises(ValueError, match="quantity.*required"):
            use_case.execute(request_missing_quantity)

        # Test missing production_line
        request_missing_line = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
        }

        with pytest.raises(ValueError, match="production_line.*required"):
            use_case.execute(request_missing_line)

    def test_create_production_batch_invalid_quantity(self):
        """Test production batch creation with invalid quantity"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )

        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        # Negative quantity
        request_negative = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": -100,
            "production_line": "Line-A1",
        }

        with pytest.raises(ValueError, match="quantity.*positive"):
            use_case.execute(request_negative)

        # Zero quantity
        request_zero = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 0,
            "production_line": "Line-A1",
        }

        with pytest.raises(ValueError, match="quantity.*positive"):
            use_case.execute(request_zero)

    def test_create_production_batch_empty_fields(self):
        """Test production batch creation with empty string fields"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )

        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        # Empty product name
        request_empty_product = {
            "charge_number": "PC-2026-001",
            "product_name": "",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        with pytest.raises(ValueError, match="product_name.*empty"):
            use_case.execute(request_empty_product)

        # Empty production line
        request_empty_line = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "",
        }

        with pytest.raises(ValueError, match="production_line.*empty"):
            use_case.execute(request_empty_line)

    def test_create_production_batch_duplicate_charge_number(self):
        """Test production batch creation with duplicate charge number"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )
        from src.domain.exceptions import DuplicateChargeNumberError

        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        # Mock repository to raise duplicate error
        mock_repository.save.side_effect = DuplicateChargeNumberError("PC-2026-001")

        request = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        # Act & Assert
        with pytest.raises(DuplicateChargeNumberError):
            use_case.execute(request)

    def test_create_production_batch_publishes_events(self):
        """Test that successful batch creation publishes domain events"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )

        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        request = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        # Mock batch creation
        created_batch = Mock()
        created_batch.get_domain_events.return_value = [Mock()]
        mock_repository.save.return_value = created_batch

        # Act
        use_case.execute(request)

        # Assert
        mock_event_publisher.publish.assert_called_once_with(
            created_batch.get_domain_events.return_value
        )

    def test_create_production_batch_repository_error_handling(self):
        """Test handling of repository errors during batch creation"""
        from src.application.use_cases.create_production_batch import (
            CreateProductionBatch,
        )
        from src.domain.exceptions import RepositoryError

        mock_repository = Mock()
        mock_event_publisher = Mock()
        use_case = CreateProductionBatch(mock_repository, mock_event_publisher)

        # Mock repository to raise error
        mock_repository.save.side_effect = RepositoryError("Database connection failed")

        request = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        # Act & Assert
        with pytest.raises(RepositoryError):
            use_case.execute(request)

        # Should not publish events if repository fails
        mock_event_publisher.publish.assert_not_called()
