import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.value_objects.charge_status import ChargeStatus
from src.domain.services.charge_number_generator import ChargeNumberGenerator
from src.infrastructure.repositories.sqlalchemy.produktionscharge_repository import (
    SQLAlchemyProduktionschargeRepository,
)
from src.infrastructure.database.database import Base, get_db
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


class TestProduktionschargeEdgeCases:
    """Edge case tests for Produktionscharge entity"""

    def setup_method(self):
        """Setup test database for each test"""
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )

    def test_batch_creation_with_minimal_data(self):
        """Test batch creation with minimal valid data"""
        batch = Produktionscharge.create("CH001", "Test Product", 1, "Line 1")

        assert batch.id is not None
        assert batch.charge_number == "CH001"
        assert batch.product_name == "Test Product"
        assert batch.quantity == 1
        assert batch.production_line == "Line 1"
        assert batch.status == ChargeStatus.ERSTELLT
        assert batch.created_at is not None
        assert batch.updated_at is not None

    def test_batch_creation_with_max_quantity(self):
        """Test batch creation with maximum quantity"""
        max_quantity = 2**31  # Large number
        batch = Produktionscharge.create("CH002", "Large Batch", max_quantity, "Line 1")

        assert batch.quantity == max_quantity

    def test_batch_creation_with_zero_quantity_fails(self):
        """Test batch creation with zero quantity fails"""
        with pytest.raises((ValueError, TypeError)):
            Produktionscharge.create("CH003", "Zero Batch", 0, "Line 1")

    def test_batch_creation_with_negative_quantity_fails(self):
        """Test batch creation with negative quantity fails"""
        with pytest.raises((ValueError, TypeError)):
            Produktionscharge.create("CH004", "Negative Batch", -100, "Line 1")

    def test_batch_creation_with_empty_strings_fails(self):
        """Test batch creation with empty strings fails"""
        with pytest.raises((ValueError, TypeError)):
            Produktionscharge.create("", "Test Product", 100, "Line 1")

        with pytest.raises((ValueError, TypeError)):
            Produktionscharge.create("CH005", "", 100, "Line 1")

        with pytest.raises((ValueError, TypeError)):
            Produktionscharge.create("CH006", "Test Product", 100, "")

    def test_release_transition_timing(self):
        """Test release operation timing"""
        batch = Produktionscharge.create("CH007", "Timing Test", 100, "Line 1")
        original_updated = batch.updated_at
        original_created = batch.created_at

        # Add small delay to ensure different timestamps
        import time

        time.sleep(0.001)

        release_time = datetime.now()
        batch.release("manager_001", release_time)

        assert batch.status == ChargeStatus.FREIGEGEBEN
        assert batch.released_by == "manager_001"
        assert batch.released_at == release_time
        assert batch.updated_at > original_updated
        assert batch.created_at == original_created

    def test_multiple_state_transitions(self):
        """Test multiple valid state transitions"""
        batch = Produktionscharge.create("CH008", "Multi Test", 100, "Line 1")

        # Create -> Release
        batch.release("manager_001")
        assert batch.status == ChargeStatus.FREIGEGEBEN

        # Manually set to inspected for testing (simulating quality inspection)
        batch._status = ChargeStatus.GEPRÜFT
        batch.clear_domain_events()

        # Inspected -> Lock
        batch.lock("supervisor_001", "Quality check failed")
        assert batch.status == ChargeStatus.GESPERRT
        assert batch.locked_by == "supervisor_001"

        # Note: Cannot unlock in current implementation
        # Would need unlock method to test lock -> other transitions

    def test_concurrent_domain_events(self):
        """Test domain event management"""
        batch = Produktionscharge.create("CH009", "Events Test", 100, "Line 1")

        # Clear initial events
        batch.clear_domain_events()
        initial_events = batch.get_domain_events()
        assert len(initial_events) == 0

        # Generate multiple events
        batch.release("manager_001")
        events_after_release = batch.get_domain_events()
        assert len(events_after_release) == 1

        # Clear events
        batch.clear_domain_events()
        events_after_clear = batch.get_domain_events()
        assert len(events_after_clear) == 0

    def test_domain_event_content(self):
        """Test domain event content and structure"""
        batch = Produktionscharge.create("CH010", "Event Content Test", 100, "Line 1")
        batch.clear_domain_events()

        release_time = datetime.now()
        released_by = "test_manager"
        batch.release(released_by, release_time)

        events = batch.get_domain_events()
        assert len(events) == 1

        event = events[0]
        assert event.aggregate_id == batch.id
        assert event.charge_number == "CH010"
        assert event.released_by == released_by
        assert event.released_at == release_time
        assert hasattr(event, "event_type")

    def test_batch_state_machine_completeness(self):
        """Test that all states are properly represented"""
        from src.domain.services.charge_status_transition_service import (
            ChargeStatusTransitionService,
        )

        service = ChargeStatusTransitionService()

        # Test all defined status values
        assert ChargeStatus.ERSTELLT in service.VALID_TRANSITIONS
        assert ChargeStatus.FREIGEGEBEN in service.VALID_TRANSITIONS
        assert ChargeStatus.GEPRÜFT in service.VALID_TRANSITIONS
        assert ChargeStatus.GESPERRT in service.VALID_TRANSITIONS
        assert ChargeStatus.ABGESCHLOSSEN in service.VALID_TRANSITIONS

    def test_batch_invariants(self):
        """Test that batch invariants are maintained"""
        batch = Produktionscharge.create("CH011", "Invariant Test", 100, "Line 1")

        # Test id is never None
        assert batch.id is not None
        assert isinstance(batch.id, str)

        # Test status is always a ChargeStatus enum
        assert isinstance(batch.status, ChargeStatus)

        # Test timestamps are datetime objects
        assert isinstance(batch.created_at, datetime)
        assert isinstance(batch.updated_at, datetime)

    def test_large_string_handling(self):
        """Test batch creation with very long strings"""
        long_name = "A" * 1000  # 1000 character name
        long_line = "B" * 500  # 500 character line

        batch = Produktionscharge.create("CH012", long_name, 100, long_line)

        assert batch.product_name == long_name
        assert batch.production_line == long_line
        assert len(batch.product_name) == 1000
        assert len(batch.production_line) == 500

    def test_special_characters_in_fields(self):
        """Test handling of special characters in string fields"""
        special_name = "Product with ßéß & spëcial chars™"
        special_line = "Line-1_áéíôû"

        batch = Produktionscharge.create("CH013", special_name, 100, special_line)

        assert batch.product_name == special_name
        assert batch.production_line == special_line
        assert batch.charge_number == "CH013"

    def test_uuid_id_generation(self):
        """Test that batch IDs are generated as UUIDs"""
        batch1 = Produktionscharge.create("CH014", "UUID Test 1", 100, "Line 1")
        batch2 = Produktionscharge.create("CH015", "UUID Test 2", 100, "Line 1")

        # IDs should be unique
        assert batch1.id != batch2.id

        # IDs should be valid UUID strings
        assert "-" in batch1.id  # UUID format check
        assert "-" in batch2.id
        assert len(batch1.id) == 36  # Standard UUID length
        assert len(batch2.id) == 36

    def test_boundary_values(self):
        """Test boundary value handling"""
        # Test minimum positive quantity
        batch = Produktionscharge.create("CH016", "Boundary Test", 1, "Line 1")
        assert batch.quantity == 1

        # Test very large but valid quantity
        large_quantity = 999999999
        batch = Produktionscharge.create(
            "CH017", "Large Quantity Test", large_quantity, "Line 1"
        )
        assert batch.quantity == large_quantity

    def test_status_machine_edge_cases(self):
        """Test status machine edge cases"""
        batch = Produktionscharge.create("CH018", "Edge Case Test", 100, "Line 1")

        # Test manual status setting for testing
        batch._set_status_for_testing(ChargeStatus.FREIGEGEBEN)
        assert batch.status == ChargeStatus.FREIGEGEBEN

        # Test that status changes update the timestamp
        original_updated = batch.updated_at
        batch._set_status_for_testing(ChargeStatus.GEPRÜFT)
        assert batch.updated_at > original_updated

    def test_error_handling_in_domain_methods(self):
        """Test error handling in domain methods"""
        batch = Produktionscharge.create("CH019", "Error Test", 100, "Line 1")

        # Test release with invalid data
        with pytest.raises(ValueError):
            batch.release("")

        with pytest.raises(ValueError):
            batch.release("  ")  # whitespace only

        # Test lock with invalid data
        batch._status = ChargeStatus.FREIGEGEBEN
        with pytest.raises(ValueError):
            batch.lock("", "No reason")

        with pytest.raises(ValueError):
            batch.lock("user", "")  # empty reason

    def test_concurrent_operations_simulation(self):
        """Test simulation of concurrent operations"""
        batch = Produktionscharge.create("CH020", "Concurrent Test", 100, "Line 1")

        # Simulate concurrent state changes
        original_status = batch.status

        # Release from one "thread"
        batch.release("manager_001")
        assert batch.status == ChargeStatus.FREIGEGEBEN

        # Try to lock from another "thread" (should work)
        batch._status = ChargeStatus.FREIGEGEBEN
        batch.lock("supervisor_001", "Concurrent lock")
        assert batch.status == ChargeStatus.GESPERRT
        assert batch.locked_by == "supervisor_001"
