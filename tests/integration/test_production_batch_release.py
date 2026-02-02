import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock


class TestProductionBatchReleaseWorkflow:
    """Integration tests for production batch creation and release workflow"""

    @pytest.fixture
    def client(self):
        """Setup FastAPI test client"""
        # This will fail until we implement the FastAPI app
        from src.main import app

        return TestClient(app)

    @pytest.fixture
    def production_batch_data(self):
        """Sample production batch data for testing"""
        return {
            "charge_number": "PC-2026-001",
            "product_name": "Premium Product A",
            "quantity": 1500,
            "production_line": "Line-Alpha-1",
        }

    def test_end_to_end_batch_creation_and_release(self, client, production_batch_data):
        """Test complete workflow: create batch -> release batch -> verify status"""
        # Step 1: Create production batch
        create_response = client.post(
            "/api/v1/production-batches", json=production_batch_data
        )

        assert create_response.status_code == 201
        batch_data = create_response.json()
        batch_id = batch_data["id"]

        # Verify initial state
        assert batch_data["status"] in [
            "erstellt",
            "freigegeben",
        ]  # Depends on implementation
        assert batch_data["charge_number"] == production_batch_data["charge_number"]

        # Step 2: Release the production batch
        release_response = client.post(f"/api/v1/production-batches/{batch_id}/release")

        assert release_response.status_code == 200
        released_data = release_response.json()

        # Verify released state
        assert released_data["status"] == "freigegeben"
        assert released_data["id"] == batch_id
        assert "released_at" in released_data
        assert "released_by" in released_data

        # Step 3: Verify batch can be retrieved and status is persisted
        get_response = client.get(f"/api/v1/production-batches/{batch_id}")

        assert get_response.status_code == 200
        final_data = get_response.json()
        assert final_data["status"] == "freigegeben"

    def test_batch_creation_persists_to_database(self, client, production_batch_data):
        """Test that created batch persists and can be retrieved"""
        # Create batch
        create_response = client.post(
            "/api/v1/production-batches", json=production_batch_data
        )
        assert create_response.status_code == 201
        batch_id = create_response.json()["id"]

        # Retrieve batch
        get_response = client.get(f"/api/v1/production-batches/{batch_id}")
        assert get_response.status_code == 200

        retrieved_data = get_response.json()
        assert retrieved_data["charge_number"] == production_batch_data["charge_number"]
        assert retrieved_data["product_name"] == production_batch_data["product_name"]
        assert retrieved_data["quantity"] == production_batch_data["quantity"]
        assert (
            retrieved_data["production_line"]
            == production_batch_data["production_line"]
        )

    def test_release_workflow_generates_domain_events(
        self, client, production_batch_data
    ):
        """Test that workflow generates appropriate domain events"""
        # This test will require mocking or inspection of event publishing
        # For now, we verify the workflow completes successfully

        with patch("src.domain.events.produktionscharge_events") as mock_events:
            # Create batch
            create_response = client.post(
                "/api/v1/production-batches", json=production_batch_data
            )
            assert create_response.status_code == 201
            batch_id = create_response.json()["id"]

            # Release batch
            release_response = client.post(
                f"/api/v1/production-batches/{batch_id}/release"
            )
            assert release_response.status_code == 200

            # Verify event was called (if mocked properly)
            # This part will be updated when we implement event publishing

    def test_multiple_batches_can_be_created_and_released_independently(self, client):
        """Test that multiple batches don't interfere with each other"""
        batch1_data = {
            "charge_number": "PC-2026-001",
            "product_name": "Product One",
            "quantity": 1000,
            "production_line": "Line-A",
        }

        batch2_data = {
            "charge_number": "PC-2026-002",
            "product_name": "Product Two",
            "quantity": 2000,
            "production_line": "Line-B",
        }

        # Create both batches
        response1 = client.post("/api/v1/production-batches", json=batch1_data)
        response2 = client.post("/api/v1/production-batches", json=batch2_data)

        assert response1.status_code == 201
        assert response2.status_code == 201

        batch1_id = response1.json()["id"]
        batch2_id = response2.json()["id"]

        # Release first batch
        release1 = client.post(f"/api/v1/production-batches/{batch1_id}/release")
        assert release1.status_code == 200
        assert release1.json()["status"] == "freigegeben"

        # Release second batch
        release2 = client.post(f"/api/v1/production-batches/{batch2_id}/release")
        assert release2.status_code == 200
        assert release2.json()["status"] == "freigegeben"

        # Verify both have correct status
        get1 = client.get(f"/api/v1/production-batches/{batch1_id}")
        get2 = client.get(f"/api/v1/production-batches/{batch2_id}")

        assert get1.json()["status"] == "freigegeben"
        assert get2.json()["status"] == "freigegeben"

    def test_workflow_with_validation_errors(self, client):
        """Test workflow behavior with invalid data"""
        invalid_data = {
            "charge_number": "",  # Invalid
            "product_name": "Test",
            "quantity": -100,  # Invalid
            "production_line": "Line-A",
        }

        # Should fail at creation
        response = client.post("/api/v1/production-batches", json=invalid_data)
        assert response.status_code == 422

        # Cannot release non-existent batch
        response = client.post("/api/v1/production-batches/fake-id/release")
        assert response.status_code == 404

    def test_workflow_performance_under_load(self, client, production_batch_data):
        """Test workflow performance with multiple concurrent operations"""
        # This is a basic performance test - can be expanded
        import time

        start_time = time.time()

        # Create 10 batches
        batch_ids = []
        for i in range(10):
            data = production_batch_data.copy()
            data["charge_number"] = f"PC-2026-{i + 1:03d}"

            response = client.post("/api/v1/production-batches", json=data)
            if response.status_code == 201:
                batch_ids.append(response.json()["id"])

        # Release all batches
        for batch_id in batch_ids:
            client.post(f"/api/v1/production-batches/{batch_id}/release")

        end_time = time.time()
        total_time = end_time - start_time

        # Should complete in reasonable time (adjust threshold as needed)
        assert total_time < 5.0, f"Workflow too slow: {total_time}s"
        assert len(batch_ids) == 10
