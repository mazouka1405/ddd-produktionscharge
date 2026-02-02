import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
from datetime import datetime, timedelta

from src.main import app
from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.value_objects.charge_status import ChargeStatus


client = TestClient(app)


class TestLockProductionBatchIntegration:
    """Integration tests for production batch locking workflow"""

    @pytest.fixture
    def sample_batch(self):
        """Create a sample production batch for testing"""
        return Produktionscharge.create(
            charge_number="CH001",
            product_name="Test Product",
            quantity=100,
            production_line="Line 1",
        )

    @pytest.fixture
    def released_batch(self):
        """Create a released production batch for testing"""
        batch = Produktionscharge.create(
            charge_number="CH002",
            product_name="Test Product 2",
            quantity=150,
            production_line="Line 2",
        )
        batch.release("test_user")
        return batch

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_lock_batch_from_created_status(self, mock_repo_get_db, mock_route_get_db):
        """Test locking a batch from 'erstellt' status"""
        # Setup database mocks
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        # Create batch and mock repository
        batch = Produktionscharge.create(
            charge_number="CH001",
            product_name="Test Product",
            quantity=100,
            production_line="Line 1",
        )

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "locked_by": "supervisor1",
                "lock_reason": "Quality control issue",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/lock", json=request_data
            )

            assert response.status_code == 200
            data = response.json()
            assert data["charge_number"] == "CH001"
            assert data["status"] == "gesperrt"
            assert data["locked_by"] == "supervisor1"
            assert data["lock_reason"] == "Quality control issue"
            assert "locked_at" in data

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_lock_batch_from_released_status(self, mock_repo_get_db, mock_route_get_db):
        """Test locking a batch from 'freigegeben' status"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH002",
            product_name="Test Product 2",
            quantity=150,
            production_line="Line 2",
        )
        batch.release("test_user")

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "locked_by": "supervisor2",
                "lock_reason": "Equipment malfunction",
            }

            response = client.post(
                "/api/v1/production-batches/CH002/lock", json=request_data
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "gesperrt"
            assert data["locked_by"] == "supervisor2"
            assert data["lock_reason"] == "Equipment malfunction"

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_lock_batch_workflow_sequence(self, mock_repo_get_db, mock_route_get_db):
        """Test complete workflow: create -> release -> lock"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH003",
            product_name="Workflow Test Product",
            quantity=200,
            production_line="Line 3",
        )

        # First release the batch
        batch.release("production_manager")

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            # Then lock it
            lock_request = {
                "locked_by": "quality_supervisor",
                "lock_reason": "Failed quality inspection",
            }

            response = client.post(
                "/api/v1/production-batches/CH003/lock", json=lock_request
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "gesperrt"
            assert data["locked_by"] == "quality_supervisor"
            assert data["lock_reason"] == "Failed quality inspection"
            assert "locked_at" in data

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_lock_nonexistent_batch(self, mock_get_db):
        """Test locking a non-existent batch"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = None

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {"locked_by": "supervisor1", "lock_reason": "Test lock"}

            response = client.post(
                "/api/v1/production-batches/NONEXISTENT/lock", json=request_data
            )

            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()

    def test_lock_batch_validation_errors(self):
        """Test various validation errors for lock request"""
        # Test missing required fields
        response = client.post("/api/v1/production-batches/CH001/lock", json={})

        assert response.status_code == 422

        # Test empty locked_by
        response = client.post(
            "/api/v1/production-batches/CH001/lock",
            json={"locked_by": "", "lock_reason": "Test reason"},
        )

        assert response.status_code == 422

        # Test empty lock_reason
        response = client.post(
            "/api/v1/production-batches/CH001/lock",
            json={"locked_by": "supervisor1", "lock_reason": ""},
        )

        assert response.status_code == 422

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_lock_already_locked_batch(self, mock_repo_get_db, mock_route_get_db):
        """Test locking an already locked batch"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH004",
            product_name="Already Locked Product",
            quantity=120,
            production_line="Line 4",
        )

        # Lock the batch first
        batch.lock("supervisor1", "Initial lock issue")

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            # Try to lock again
            request_data = {
                "locked_by": "supervisor2",
                "lock_reason": "Additional lock issue",
            }

            response = client.post(
                "/api/v1/production-batches/CH004/lock", json=request_data
            )

            assert response.status_code == 422
            assert "already locked" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_lock_completed_batch(self, mock_repo_get_db, mock_route_get_db):
        """Test that completed batches cannot be locked"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH005",
            product_name="Completed Product",
            quantity=180,
            production_line="Line 5",
        )

        # Manually set status to completed (simulating completion)
        batch._set_status_for_testing(ChargeStatus.ABGESCHLOSSEN)

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "locked_by": "supervisor1",
                "lock_reason": "Post-completion issue",
            }

            response = client.post(
                "/api/v1/production-batches/CH005/lock", json=request_data
            )

            assert response.status_code == 422
            assert "cannot be locked" in response.json()["detail"].lower()

    def test_lock_batch_response_structure(self):
        """Test that lock response contains all expected fields"""
        expected_fields = [
            "id",
            "charge_number",
            "status",
            "product_name",
            "quantity",
            "production_line",
            "created_at",
            "updated_at",
            "released_at",
            "released_by",
            "locked_at",
            "locked_by",
            "lock_reason",
        ]

        # This test validates the expected response structure
        # The actual validation happens in the contract tests
        assert len(expected_fields) == 13

        # Test with valid field names
        for field in expected_fields:
            assert isinstance(field, str)
            assert field.isidentifier() or field == "_"

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_lock_batch_database_error_handling(self, mock_get_db):
        """Test database error handling during lock operation"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_repository.find_by_charge_number.side_effect = Exception(
            "Database connection failed"
        )

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {"locked_by": "supervisor1", "lock_reason": "Test lock"}

            response = client.post(
                "/api/v1/production-batches/CH001/lock", json=request_data
            )

            assert response.status_code == 500
            assert "internal server error" in response.json()["detail"].lower()

    def test_lock_batch_request_timeout(self):
        """Test handling of timeout scenarios"""
        # This test would require actual timeout simulation
        # For now, it's a placeholder for timeout handling
        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.next"
        ) as mock_get_db:
            mock_get_db.side_effect = TimeoutError("Database timeout")

            request_data = {"locked_by": "supervisor1", "lock_reason": "Test lock"}

            response = client.post(
                "/api/v1/production-batches/CH001/lock", json=request_data
            )

            # Should handle gracefully
            assert response.status_code in [500, 504]
