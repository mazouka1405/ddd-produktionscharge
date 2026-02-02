# Use for publishing domain events
from src.domain.events.produktionscharge_events import ProduktionschargeFreigegeben


class DomainEventPublisher:
    """Simple in-memory event publisher for development"""

    def __init__(self):
        self.published_events = []

    def publish(self, events):
        """Publish domain events"""
        for event in events:
            self.published_events.append(event)
            print(f"Event published: {event.event_type} - {event.aggregate_id}")

    def get_published_events(self):
        """Get all published events for testing"""
        return self.published_events

    def clear(self):
        """Clear published events"""
        self.published_events.clear()
