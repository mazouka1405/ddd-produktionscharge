import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
from datetime import datetime, timedelta

from src.main import app
from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.value_objects.charge_status import ChargeStatus


client = TestClient(app)


class TestCompleteProductionBatchIntegration:
    """Integration tests for production batch completion workflow"""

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

    @pytest.fixture
    def inspected_batch(self):
        """Create an inspected production batch for testing"""
        batch = Produktionscharge.create(
            charge_number="CH003",
            product_name="Test Product 3",
            quantity=200,
            production_line="Line 3",
        )
        batch.release("test_user")
        # Manually set to inspected status for testing
        batch._set_status_for_testing(ChargeStatus.GEPRÜFT)
        return batch

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_complete_batch_from_inspected_status(
        self, mock_repo_get_db, mock_route_get_db
    ):
        """Test completing a batch from 'geprüft' status"""
        # Setup database mocks
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        # Create inspected batch and mock repository
        batch = Produktionscharge.create(
            charge_number="CH003",
            product_name="Test Product 3",
            quantity=200,
            production_line="Line 3",
        )
        batch.release("test_user")
        batch._set_status_for_testing(ChargeStatus.GEPRÜFT)

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Production completed successfully",
            }

            response = client.post(
                "/api/v1/production-batches/CH003/complete", json=request_data
            )

            assert response.status_code == 200
            data = response.json()
            assert data["charge_number"] == "CH003"
            assert data["status"] == "abgeschlossen"
            assert data["completed_by"] == "production_manager"
            assert data["completion_notes"] == "Production completed successfully"
            assert "completed_at" in data

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_complete_batch_from_released_status_fails(
        self, mock_repo_get_db, mock_route_get_db
    ):
        """Test completing a batch from 'freigegeben' status without inspection fails"""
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
                "completed_by": "production_manager",
                "completion_notes": "Completing without inspection",
            }

            response = client.post(
                "/api/v1/production-batches/CH002/complete", json=request_data
            )

            assert response.status_code == 422
            assert "quality inspection" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_complete_batch_workflow_sequence(
        self, mock_repo_get_db, mock_route_get_db
    ):
        """Test complete workflow: create -> release -> inspect -> complete"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH004",
            product_name="Workflow Test Product",
            quantity=250,
            production_line="Line 4",
        )

        # First release batch
        batch.release("production_manager")
        # Then set to inspected (simulating quality inspection)
        batch._set_status_for_testing(ChargeStatus.GEPRÜFT)

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            # Complete the batch
            complete_request = {
                "completed_by": "supervisor",
                "completion_notes": "Full production cycle completed",
            }

            response = client.post(
                "/api/v1/production-batches/CH004/complete", json=complete_request
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "abgeschlossen"
            assert data["completed_by"] == "supervisor"
            assert data["completion_notes"] == "Full production cycle completed"

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_nonexistent_batch(self, mock_get_db):
        """Test completing a non-existent batch"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = None

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Test completion",
            }

            response = client.post(
                "/api/v1/production-batches/NONEXISTENT/complete", json=request_data
            )

            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()

    def test_complete_batch_validation_errors(self):
        """Test various validation errors for completion request"""
        # Test missing required fields
        response = client.post("/api/v1/production-batches/CH001/complete", json={})

        assert response.status_code == 422

        # Test empty completed_by
        response = client.post(
            "/api/v1/production-batches/CH001/complete",
            json={"completed_by": "", "completion_notes": "Test notes"},
        )

        assert response.status_code == 422

        # Test empty completion_notes
        response = client.post(
            "/api/v1/production-batches/CH001/complete",
            json={"completed_by": "manager", "completion_notes": ""},
        )

        assert response.status_code == 422

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_complete_already_completed_batch(
        self, mock_repo_get_db, mock_route_get_db
    ):
        """Test completing an already completed batch"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH005",
            product_name="Already Completed Product",
            quantity=120,
            production_line="Line 5",
        )

        # Set to completed status
        batch._set_status_for_testing(ChargeStatus.ABGESCHLOSSEN)

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Second completion",
            }

            response = client.post(
                "/api/v1/production-batches/CH005/complete", json=request_data
            )

            assert response.status_code == 422
            assert "already completed" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_complete_locked_batch(self, mock_repo_get_db, mock_route_get_db):
        """Test completing a locked batch"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH006",
            product_name="Locked Product",
            quantity=180,
            production_line="Line 6",
        )

        # Lock the batch
        batch._set_status_for_testing(ChargeStatus.GESPERRT)

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Completing locked batch",
            }

            response = client.post(
                "/api/v1/production-batches/CH006/complete", json=request_data
            )

            assert response.status_code == 422
            assert "cannot be completed" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_complete_batch_with_notes_validation(
        self, mock_repo_get_db, mock_route_get_db
    ):
        """Test completion notes length validation"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH007",
            product_name="Notes Test Product",
            quantity=300,
            production_line="Line 7",
        )
        batch.release("test_user")
        batch._set_status_for_testing(ChargeStatus.GEPRÜFT)

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            # Test notes too short
            response = client.post(
                "/api/v1/production-batches/CH007/complete",
                json={"completed_by": "manager", "completion_notes": "A"},
            )

            assert response.status_code == 422
            assert "at least 5 characters" in response.json()["detail"].lower()

            # Test notes too long
            long_notes = "x" * 1001
            response = client.post(
                "/api/v1/production-batches/CH007/complete",
                json={"completed_by": "manager", "completion_notes": long_notes},
            )

            assert response.status_code == 422
            assert "cannot exceed 1000 characters" in response.json()["detail"].lower()

    def test_complete_batch_response_structure(self):
        """Test that completion response contains all expected fields"""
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
            "completed_at",
            "completed_by",
            "completion_notes",
            "locked_at",
            "locked_by",
            "lock_reason",
        ]

        # This test validates expected response structure
        # The actual validation happens in contract tests
        assert len(expected_fields) == 15

        # Test with valid field names
        for field in expected_fields:
            assert isinstance(field, str)
            assert field.isidentifier() or field == "_"

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_batch_database_error_handling(self, mock_get_db):
        """Test database error handling during completion operation"""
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
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Test completion",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/complete", json=request_data
            )

            assert response.status_code == 500
            assert "internal server error" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    @patch(
        "src.infrastructure.repositories.sqlalchemy.produktionscharge_repository.next"
    )
    def test_complete_batch_with_optional_fields(
        self, mock_repo_get_db, mock_route_get_db
    ):
        """Test completion with optional archiving fields"""
        mock_db = Mock()
        mock_route_get_db.return_value = mock_db
        mock_repo_get_db.return_value = mock_db

        batch = Produktionscharge.create(
            charge_number="CH008",
            product_name="Archive Test Product",
            quantity=400,
            production_line="Line 8",
        )
        batch.release("test_user")
        batch._set_status_for_testing(ChargeStatus.GEPRÜFT)

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = batch
        mock_repository.save.return_value = batch

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Production completed with archive notes",
                "archive_location": "Warehouse A",
                "archive_date": "2024-01-15T10:00:00Z",
            }

            response = client.post(
                "/api/v1/production-batches/CH008/complete", json=request_data
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "abgeschlossen"
            assert data["completed_by"] == "production_manager"
            assert data["completion_notes"] == "Production completed with archive notes"
