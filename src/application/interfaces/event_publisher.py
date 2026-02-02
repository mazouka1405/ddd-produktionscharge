from abc import ABC, abstractmethod
from typing import List


class EventPublisher(ABC):
    """Interface for publishing domain events"""

    @abstractmethod
    def publish(self, events: List[object]) -> None:
        """Publish domain events to external systems"""
        pass
