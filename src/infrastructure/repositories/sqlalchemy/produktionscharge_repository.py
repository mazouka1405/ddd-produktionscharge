from typing import List, Optional

from src.application.interfaces.repositories import ProduktionschargeRepository
from src.domain.entities.produktionscharge import Produktionscharge
from src.domain.exceptions import ProductionBatchNotFoundError, RepositoryError


class SQLAlchemyProduktionschargeRepository(ProduktionschargeRepository):
    """SQLAlchemy implementation of Produktionscharge repository"""

    def __init__(self, session):
        self.session = session

    def save(self, batch: Produktionscharge) -> Produktionscharge:
        """Save a production batch to repository"""
        try:
            self.session.add(batch)
            self.session.commit()
            return batch
        except Exception as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to save production batch: {str(e)}")

    def find_by_charge_number(self, charge_number: str) -> Optional[Produktionscharge]:
        """Find production batch by charge number"""
        try:
            return (
                self.session.query(Produktionscharge)
                .filter(Produktionscharge.charge_number == charge_number)
                .first()
            )
        except Exception as e:
            raise RepositoryError(f"Failed to find production batch: {str(e)}")

    def find_by_id(self, batch_id: str) -> Optional[Produktionscharge]:
        """Find production batch by ID"""
        try:
            return (
                self.session.query(Produktionscharge)
                .filter(Produktionscharge.id == batch_id)
                .first()
            )
        except Exception as e:
            raise RepositoryError(f"Failed to find production batch: {str(e)}")

    def find_all(self) -> List[Produktionscharge]:
        """Find all production batches"""
        try:
            return self.session.query(Produktionscharge).all()
        except Exception as e:
            raise RepositoryError(f"Failed to find all production batches: {str(e)}")

    def find_by_status(self, status: str) -> List[Produktionscharge]:
        """Find production batches by status"""
        try:
            return (
                self.session.query(Produktionscharge)
                .filter(Produktionscharge.status == status)
                .all()
            )
        except Exception as e:
            raise RepositoryError(
                f"Failed to find production batches by status: {str(e)}"
            )

    def delete(self, batch_id: str) -> None:
        """Delete a production batch by ID"""
        try:
            batch = (
                self.session.query(Produktionscharge)
                .filter(Produktionscharge.id == batch_id)
                .first()
            )

            if batch:
                self.session.delete(batch)
                self.session.commit()
        except Exception as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to delete production batch: {str(e)}")

    def exists_by_charge_number(self, charge_number: str) -> bool:
        """Check if batch with charge number exists"""
        try:
            return (
                self.session.query(Produktionscharge)
                .filter(Produktionscharge.charge_number == charge_number)
                .first()
                is not None
            )
        except Exception as e:
            raise RepositoryError(f"Failed to check charge number existence: {str(e)}")
