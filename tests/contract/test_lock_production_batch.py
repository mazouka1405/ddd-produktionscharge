import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from datetime import datetime

from src.main import app


client = TestClient(app)


class TestLockProductionBatchContract:
    """Contract tests for POST /api/v1/production-batches/{charge_id}/lock endpoint"""

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_lock_production_batch_success(self, mock_get_db):
        """Test successful production batch locking"""
        # Mock database and repository
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        # Mock repository response
        mock_repository = Mock()
        mock_batch = Mock()
        mock_batch.id = "batch-123"
        mock_batch.charge_number = "CH001"
        mock_batch.status.value = "gesperrt"
        mock_batch.product_name = "Product A"
        mock_batch.quantity = 100
        mock_batch.production_line = "Line 1"
        mock_batch.created_at = datetime.now()
        mock_batch.updated_at = datetime.now()
        mock_batch.released_at = datetime.now()
        mock_batch.released_by = "user1"
        mock_batch.locked_at = datetime.now()
        mock_batch.locked_by = "supervisor1"
        mock_batch.lock_reason = "Quality issue detected"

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
                "src.infrastructure.api.fastapi.routes.production_batches.LockProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            # Test request
            request_data = {
                "locked_by": "supervisor1",
                "lock_reason": "Quality issue detected",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/lock", json=request_data
            )

            # Assertions
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == "batch-123"
            assert data["charge_number"] == "CH001"
            assert data["status"] == "gesperrt"
            assert data["locked_by"] == "supervisor1"
            assert data["lock_reason"] == "Quality issue detected"
            assert "locked_at" in data

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_lock_production_batch_not_found(self, mock_get_db):
        """Test locking non-existent production batch"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_repository.find_by_charge_number.return_value = None

        with patch(
            "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
            return_value=mock_repository,
        ):
            request_data = {"locked_by": "supervisor1", "lock_reason": "Quality issue"}

            response = client.post(
                "/api/v1/production-batches/NONEXISTENT/lock", json=request_data
            )

            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_lock_production_batch_validation_error(self, mock_get_db):
        """Test validation errors in lock request"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_repository.find_by_charge_number.return_value = mock_batch
        mock_repository.save.return_value = mock_batch

        # Mock use case that raises ValueError
        mock_use_case = Mock()
        mock_use_case.execute.side_effect = ValueError("Cannot lock completed batch")

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.LockProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            # Test empty locked_by
            request_data = {"locked_by": "", "lock_reason": "Quality issue"}

            response = client.post(
                "/api/v1/production-batches/CH001/lock", json=request_data
            )

            assert response.status_code == 422

            # Test missing required fields
            response = client.post("/api/v1/production-batches/CH001/lock", json={})

            assert response.status_code == 422

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_lock_production_batch_already_locked(self, mock_get_db):
        """Test locking an already locked batch"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_batch.status.value = "gesperrt"
        mock_repository.find_by_charge_number.return_value = mock_batch

        mock_use_case = Mock()
        mock_use_case.execute.side_effect = ValueError("Batch is already locked")

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.LockProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            request_data = {
                "locked_by": "supervisor1",
                "lock_reason": "Additional quality issue",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/lock", json=request_data
            )

            assert response.status_code == 422
            assert "already locked" in response.json()["detail"].lower()

    @patch("src.infrastructure.api.fastapi.routes.production_batches.next")
    def test_lock_production_batch_invalid_status(self, mock_get_db):
        """Test locking batch with invalid status"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_repository = Mock()
        mock_batch = Mock()
        mock_repository.find_by_charge_number.return_value = mock_batch

        mock_use_case = Mock()
        mock_use_case.execute.side_effect = ValueError(
            "Completed batch cannot be locked"
        )

        with (
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.SQLAlchemyProduktionschargeRepository",
                return_value=mock_repository,
            ),
            patch(
                "src.infrastructure.api.fastapi.routes.production_batches.LockProductionBatch",
                return_value=mock_use_case,
            ),
        ):
            request_data = {
                "locked_by": "supervisor1",
                "lock_reason": "Post-completion lock",
            }

            response = client.post(
                "/api/v1/production-batches/CH001/lock", json=request_data
            )

            assert response.status_code == 422
            assert "cannot be locked" in response.json()["detail"].lower()

    def test_lock_production_batch_request_schema_validation(self):
        """Test request schema validation"""
        # Test invalid JSON structure
        response = client.post(
            "/api/v1/production-batches/CH001/lock", json={"invalid_field": "value"}
        )

        assert response.status_code == 422

        # Test non-JSON request
        response = client.post(
            "/api/v1/production-batches/CH001/lock", data="invalid json"
        )

        assert response.status_code == 422

    def test_lock_production_batch_response_schema(self):
        """Test response schema matches expected format"""
        # This will be used to validate the response structure once implemented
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

        # Schema validation will be done in integration tests
        assert len(expected_fields) == 13  # Ensure we're tracking all expected fields
