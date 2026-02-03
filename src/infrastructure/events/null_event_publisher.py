from src.application.interfaces.event_publisher import EventPublisher
from typing import List


class NullEventPublisher(EventPublisher):
    """Null object pattern implementation of EventPublisher that does nothing"""

    def publish(self, events: List[object]) -> None:
        """Do nothing - this is a null implementation"""
        pass
