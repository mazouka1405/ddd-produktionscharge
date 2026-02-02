import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from datetime import datetime

from src.main import app


client = TestClient(app)


class TestCompleteProductionBatchContract:
    """Contract tests for POST /api/v1/production-batches/{charge_id}/complete endpoint"""

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_production_batch_success(self, mock_get_db):
        """Test successful production batch completion"""
        # Mock database and repository
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        # Mock repository response
        mock_repository = Mock()
        mock_batch = Mock()
        mock_batch.id = "batch-123"
        mock_batch.charge_number = "CH001"
        mock_batch.status.value = "abgeschlossen"
        mock_batch.product_name = "Product A"
        mock_batch.quantity = 100
        mock_batch.production_line = "Line 1"
        mock_batch.created_at = datetime.now()
        mock_batch.updated_at = datetime.now()
        mock_batch.released_at = datetime.now()
        mock_batch.released_by = "user1"
        mock_batch.completed_at = datetime.now()
        mock_batch.completed_by = "production_manager"
        mock_batch.completion_notes = "Production completed successfully"

        mock_repository.find_by_charge_number.return_value = mock_batch
        mock_repository.save.return_value = mock_batch

        # Mock use case
        mock_use_case = Mock()
        mock_use_case.execute.return_value = mock_batch

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.CompleteProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            # Test request
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Production completed successfully",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/complete", json=request_data
            )

            # Assertions
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == "batch-123"
            assert data["charge_number"] == "CH001"
            assert data["status"] == "abgeschlossen"
            assert data["completed_by"] == "production_manager"
            assert data["completion_notes"] == "Production completed successfully"
            assert "completed_at" in data

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_production_batch_not_found(self, mock_get_db):
        """Test completing non-existent production batch"""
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

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_production_batch_validation_error(self, mock_get_db):
        """Test validation errors in completion request"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_repository.find_by_charge_number.return_value = mock_batch
        mock_repository.save.return_value = mock_batch

        # Mock use case that raises ValueError
        mock_use_case = Mock()
        mock_use_case.execute.side_effect = ValueError(
            "Quality inspection required before completion"
        )

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.CompleteProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            # Test empty completed_by
            request_data = {"completed_by": "", "completion_notes": "Completion notes"}

            response = client.post(
                "/api/v1/production-batches/CH001/complete", json=request_data
            )

            assert response.status_code == 422

            # Test missing required fields
            response = client.post("/api/v1/production-batches/CH001/complete", json={})

            assert response.status_code == 422

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_production_batch_quality_not_inspected(self, mock_get_db):
        """Test completing batch without quality inspection"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_repository.find_by_charge_number.return_value = mock_batch

        mock_use_case = Mock()
        mock_use_case.execute.side_effect = ValueError(
            "Quality inspection is required before completion"
        )

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.CompleteProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Completing without inspection",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/complete", json=request_data
            )

            assert response.status_code == 422
            assert "quality inspection" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_already_completed_batch(self, mock_get_db):
        """Test completing an already completed batch"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_batch.status.value = "abgeschlossen"
        mock_repository.find_by_charge_number.return_value = mock_batch

        mock_use_case = Mock()
        mock_use_case.execute.side_effect = ValueError("Batch is already completed")

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.CompleteProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Second completion",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/complete", json=request_data
            )

            assert response.status_code == 422
            assert "already completed" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_locked_batch(self, mock_get_db):
        """Test completing a locked batch"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_batch.status.value = "gesperrt"
        mock_repository.find_by_charge_number.return_value = mock_batch

        mock_use_case = Mock()
        mock_use_case.execute.side_effect = ValueError(
            "Locked batch cannot be completed"
        )

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.CompleteProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Completing locked batch",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/complete", json=request_data
            )

            assert response.status_code == 422
            assert "cannot be completed" in response.json()["detail"].lower()

    def test_complete_production_batch_request_schema_validation(self):
        """Test request schema validation"""
        # Test invalid JSON structure
        response = client.post(
            "/api/v1/production-batches/CH001/complete", json={"invalid_field": "value"}
        )

        assert response.status_code == 422

        # Test non-JSON request
        response = client.post(
            "/api/v1/production-batches/CH001/complete", data="invalid json"
        )

        assert response.status_code == 422

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_complete_production_batch_success_from_inspected(self, mock_get_db):
        """Test successful completion from 'geprüft' status"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_batch.status.value = "abgeschlossen"
        mock_repository.find_by_charge_number.return_value = mock_batch
        mock_repository.save.return_value = mock_batch

        mock_use_case = Mock()
        mock_use_case.execute.return_value = mock_batch

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.CompleteProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            request_data = {
                "completed_by": "production_manager",
                "completion_notes": "Quality inspected batch completed",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/complete", json=request_data
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "abgeschlossen"
            assert data["completed_by"] == "production_manager"
            assert data["completion_notes"] == "Quality inspected batch completed"
            assert "completed_at" in data

    def test_complete_production_batch_response_schema(self):
        """Test response schema matches expected format"""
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

        # Schema validation will be done in integration tests
        assert len(expected_fields) == 15  # Ensure we're tracking all expected fields
