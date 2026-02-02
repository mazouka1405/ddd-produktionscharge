from abc import ABC, abstractmethod
from typing import List, Optional

from src.domain.entities.produktionscharge import Produktionscharge


class ProduktionschargeRepository(ABC):
    """Repository interface for Produktionscharge aggregate"""

    @abstractmethod
    def save(self, batch: Produktionscharge) -> Produktionscharge:
        """Save a production batch to repository"""
        pass

    @abstractmethod
    def find_by_charge_number(self, charge_number: str) -> Optional[Produktionscharge]:
        """Find production batch by charge number"""
        pass

    @abstractmethod
    def find_by_id(self, batch_id: str) -> Optional[Produktionscharge]:
        """Find production batch by ID"""
        pass

    @abstractmethod
    def find_all(self) -> List[Produktionscharge]:
        """Find all production batches"""
        pass

    @abstractmethod
    def find_by_status(self, status: str) -> List[Produktionscharge]:
        """Find production batches by status"""
        pass

    @abstractmethod
    def delete(self, batch_id: str) -> None:
        """Delete a production batch by ID"""
        pass

    @abstractmethod
    def exists_by_charge_number(self, charge_number: str) -> bool:
        """Check if batch with charge number exists"""
        pass
