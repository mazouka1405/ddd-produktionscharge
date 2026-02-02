import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock
import json


class TestCreateProductionBatch:
    """Contract tests for POST /api/v1/production-batches endpoint"""

    @pytest.fixture
    def client(self):
        """Setup FastAPI test client"""
        # This will fail until we implement the FastAPI app
        from src.main import app

        return TestClient(app)

    def test_create_production_batch_success(self, client):
        """Test successful production batch creation returns 201"""
        request_data = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }

        response = client.post("/api/v1/production-batches", json=request_data)

        assert response.status_code == 201
        data = response.json()
        assert data["charge_number"] == "PC-2026-001"
        assert data["status"] == "freigegeben"
        assert "id" in data
        assert "created_at" in data

    def test_create_production_batch_duplicate_charge_number(self, client):
        """Test duplicate charge number returns 400"""
        # First create a batch
        request_data = {
            "charge_number": "PC-2026-001",
            "product_name": "Test Product",
            "quantity": 1000,
            "production_line": "Line-A1",
        }
        client.post("/api/v1/production-batches", json=request_data)

        # Try to create same batch again
        response = client.post("/api/v1/production-batches", json=request_data)

        assert response.status_code == 400
        assert "duplicate" in response.json()["detail"].lower()

    def test_create_production_batch_invalid_data(self, client):
        """Test invalid request data returns 422"""
        invalid_data = {
            "charge_number": "",  # Empty charge number
            "quantity": -100,  # Negative quantity
        }

        response = client.post("/api/v1/production-batches", json=invalid_data)

        assert response.status_code == 422

    def test_create_production_batch_missing_required_fields(self, client):
        """Test missing required fields returns 422"""
        incomplete_data = {
            "product_name": "Test Product"
            # Missing charge_number, quantity, production_line
        }

        response = client.post("/api/v1/production-batches", json=incomplete_data)

        assert response.status_code == 422

    def test_create_production_batch_response_structure(self, client):
        """Test response structure matches OpenAPI specification"""
        request_data = {
            "charge_number": "PC-2026-002",
            "product_name": "Test Product",
            "quantity": 500,
            "production_line": "Line-B2",
        }

        response = client.post("/api/v1/production-batches", json=request_data)

        assert response.status_code == 201
        data = response.json()

        # Verify all required fields are present
        required_fields = [
            "id",
            "charge_number",
            "status",
            "product_name",
            "quantity",
            "production_line",
            "created_at",
            "updated_at",
        ]
        for field in required_fields:
            assert field in data, f"Missing field: {field}"

        # Verify status is valid enum value
        assert data["status"] == "freigegeben"
