import pytest
from unittest.mock import Mock, patch
from datetime import datetime

# Import will fail until we implement the domain entity
# from src.domain.entities.produktionscharge import Produktionscharge
# from src.domain.value_objects.charge_status import ChargeStatus
# from src.domain.value_objects.charge_number import ChargeNumber


class TestProduktionscharge:
    """Unit tests for Produktionscharge aggregate entity"""

    def test_release_newly_created_batch_succeeds(self):
        """Test releasing a newly created batch changes status to freigegeben"""
        # This will fail until we implement the domain entity
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        # Create batch with initial status
        charge_number = "PC-2026-001"
        batch = Produktionscharge.create(charge_number, "Test Product", 1000, "Line-A1")

        # Verify initial status
        assert batch.status == ChargeStatus.ERSTELLT

        # Release the batch
        release_time = datetime.now()
        released_by = "production_manager_001"
        batch.release(released_by, release_time)

        # Verify state changes
        assert batch.status == ChargeStatus.FREIGEGEBEN
        assert batch.released_at == release_time
        assert batch.released_by == released_by

        # Verify domain event was generated
        events = batch.get_domain_events()
        assert len(events) == 1
        assert events[0].event_type == "ProduktionschargeFreigegeben"
        assert events[0].aggregate_id == batch.id

    def test_release_already_released_batch_fails(self):
        """Test releasing an already released batch raises exception"""
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        # Create and release batch
        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        batch.release("manager_001")

        # Try to release again - should raise exception
        with pytest.raises(ValueError, match="already released"):
            batch.release("manager_002")

        # Status should remain unchanged
        assert batch.status == ChargeStatus.FREIGEGEBEN

    def test_release_completed_batch_fails(self):
        """Test releasing a completed batch raises exception"""
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        # Create batch and manually set to completed status
        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        batch._status = ChargeStatus.ABGESCHLOSSEN

        # Try to release completed batch - should raise exception
        with pytest.raises(ValueError, match="cannot be released"):
            batch.release("manager_001")

        # Status should remain unchanged
        assert batch.status == ChargeStatus.ABGESCHLOSSEN

    def test_release_locked_batch_fails(self):
        """Test releasing a locked batch raises exception"""
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        # Create batch and manually set to locked status
        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        batch._status = ChargeStatus.GESPERRT

        # Try to release locked batch - should raise exception
        with pytest.raises(ValueError, match="locked.*cannot be released"):
            batch.release("manager_001")

        # Status should remain unchanged
        assert batch.status == ChargeStatus.GESPERRT

    def test_release_generates_proper_domain_event(self):
        """Test that release operation generates correct domain event"""
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.events.produktionscharge_events import (
            ProduktionschargeFreigegeben,
        )

        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")

        # Clear any initial events
        batch.clear_domain_events()

        # Release batch
        released_by = "production_manager_001"
        release_time = datetime.now()
        batch.release(released_by, release_time)

        # Verify domain event
        events = batch.get_domain_events()
        assert len(events) == 1

        event = events[0]
        assert isinstance(event, ProduktionschargeFreigegeben)
        assert event.aggregate_id == batch.id
        assert event.charge_number == "PC-2026-001"
        assert event.released_by == released_by
        assert event.released_at == release_time

    def test_release_updates_audit_fields(self):
        """Test that release operation updates audit fields correctly"""
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")
        original_updated_at = batch.updated_at

        # Wait a moment to ensure different timestamp
        import time

        time.sleep(0.001)

        # Release batch
        release_time = datetime.now()
        batch.release("manager_001", release_time)

        # Verify audit fields
        assert batch.released_at == release_time
        assert batch.released_by == "manager_001"
        assert batch.updated_at > original_updated_at

    def test_release_validates_business_rules(self):
        """Test that release operation validates all business rules"""
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")

        # Test with empty released_by
        with pytest.raises(ValueError, match="released_by.*required"):
            batch.release("")

        # Test with None released_by
        with pytest.raises(ValueError, match="released_by.*required"):
            batch.release(None)

        # Status should remain unchanged
        assert batch.status == ChargeStatus.ERSTELLT

    def test_release_idempotency_with_same_user(self):
        """Test release behavior when same user tries to release twice"""
        from src.domain.entities.produktionscharge import Produktionscharge
        from src.domain.value_objects.charge_status import ChargeStatus

        batch = Produktionscharge.create("PC-2026-001", "Test Product", 1000, "Line-A1")

        # First release should succeed
        batch.release("manager_001")
        assert batch.status == ChargeStatus.FREIGEGEBEN

        # Second release should fail regardless of user
        with pytest.raises(ValueError):
            batch.release("manager_001")
