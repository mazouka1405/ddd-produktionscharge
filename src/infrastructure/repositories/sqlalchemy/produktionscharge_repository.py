from typing import List, Optional
from datetime import datetime

from src.application.interfaces.repositories import ProduktionschargeRepository
from src.domain.entities.produktionscharge import (
    Produktionscharge as DomainProduktionscharge,
)
from src.domain.value_objects.charge_number import ChargeNumber
from src.domain.value_objects.charge_status import ChargeStatus
from src.infrastructure.database.models import ProduktionschargeModel
from src.domain.exceptions import ProductionBatchNotFoundError, RepositoryError


class SQLAlchemyProduktionschargeRepository(ProduktionschargeRepository):
    """SQLAlchemy implementation of Produktionscharge repository"""

    def __init__(self, session):
        self.session = session

    def save(self, batch: DomainProduktionscharge) -> DomainProduktionscharge:
        """Save a production batch to repository"""
        try:
            # Convert domain entity to model
            model = ProduktionschargeModel(
                id=batch.id,
                charge_number=str(batch.charge_number),
                product_name=batch.product_name,
                quantity=batch.quantity,
                production_line=batch.production_line,
                status=batch.status.value,
                created_at=batch.created_at,
                updated_at=batch.updated_at,
                released_at=getattr(batch, "released_at", None),
                released_by=getattr(batch, "released_by", None),
                locked_at=getattr(batch, "locked_at", None),
                locked_by=getattr(batch, "locked_by", None),
                lock_reason=getattr(batch, "lock_reason", None),
                completed_at=getattr(batch, "completed_at", None),
                completed_by=getattr(batch, "completed_by", None),
                completion_notes=getattr(batch, "completion_notes", None),
                archive_location=getattr(batch, "archive_location", None),
                archive_date=getattr(batch, "archive_date", None),
            )

            self.session.add(model)
            self.session.commit()
            return batch
        except Exception as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to save production batch: {str(e)}")

    def find_by_charge_number(
        self, charge_number: str
    ) -> Optional[DomainProduktionscharge]:
        """Find a production batch by charge number"""
        try:
            model = (
                self.session.query(ProduktionschargeModel)
                .filter(ProduktionschargeModel.charge_number == charge_number)
                .first()
            )

            if not model:
                return None

            # Convert model to domain entity
            return DomainProduktionscharge(
                id=model.id,
                charge_number=ChargeNumber(model.charge_number),
                product_name=model.product_name,
                quantity=model.quantity,
                production_line=model.production_line,
                status=ChargeStatus(model.status),
                created_at=model.created_at,
                updated_at=model.updated_at,
            )
        except Exception as e:
            raise RepositoryError(f"Failed to find production batch: {str(e)}")

    def find_by_id(self, id: str) -> Optional[DomainProduktionscharge]:
        """Find a production batch by ID"""
        try:
            model = (
                self.session.query(ProduktionschargeModel)
                .filter(ProduktionschargeModel.id == id)
                .first()
            )

            if not model:
                return None

            # Convert model to domain entity
            return DomainProduktionscharge(
                id=model.id,
                charge_number=ChargeNumber(model.charge_number),
                product_name=model.product_name,
                quantity=model.quantity,
                production_line=model.production_line,
                status=ChargeStatus(model.status),
                created_at=model.created_at,
                updated_at=model.updated_at,
            )
        except Exception as e:
            raise RepositoryError(f"Failed to find production batch: {str(e)}")

    def find_all(self) -> List[DomainProduktionscharge]:
        """Find all production batches"""
        try:
            models = self.session.query(ProduktionschargeModel).all()

            # Convert models to domain entities
            batches = []
            for model in models:
                batch = DomainProduktionscharge(
                    id=model.id,
                    charge_number=ChargeNumber(model.charge_number),
                    product_name=model.product_name,
                    quantity=model.quantity,
                    production_line=model.production_line,
                    status=ChargeStatus(model.status),
                    created_at=model.created_at,
                    updated_at=model.updated_at,
                )
                batches.append(batch)
            return batches
        except Exception as e:
            raise RepositoryError(f"Failed to find all production batches: {str(e)}")

    def find_by_status(self, status: str) -> List[DomainProduktionscharge]:
        """Find production batches by status"""
        try:
            models = (
                self.session.query(ProduktionschargeModel)
                .filter(ProduktionschargeModel.status == status)
                .all()
            )

            # Convert models to domain entities
            batches = []
            for model in models:
                batch = DomainProduktionscharge(
                    id=model.id,
                    charge_number=ChargeNumber(model.charge_number),
                    product_name=model.product_name,
                    quantity=model.quantity,
                    production_line=model.production_line,
                    status=ChargeStatus(model.status),
                    created_at=model.created_at,
                    updated_at=model.updated_at,
                )
                # Use testing helper to set status if available
                if hasattr(batch, "_set_status_for_testing"):
                    batch._set_status_for_testing(ChargeStatus(model.status))
                batches.append(batch)
            return batches
        except Exception as e:
            raise RepositoryError(f"Failed to find batches by status: {str(e)}")

    def exists_by_charge_number(self, charge_number: str) -> bool:
        """Check if batch with charge number exists"""
        try:
            return (
                self.session.query(ProduktionschargeModel)
                .filter(ProduktionschargeModel.charge_number == charge_number)
                .first()
                is not None
            )
        except Exception as e:
            raise RepositoryError(f"Failed to check charge number existence: {str(e)}")

    def delete(self, id: str) -> bool:
        """Delete a production batch by ID"""
        try:
            model = (
                self.session.query(ProduktionschargeModel)
                .filter(ProduktionschargeModel.id == id)
                .first()
            )

            if not model:
                return False

            self.session.delete(model)
            self.session.commit()
            return True
        except Exception as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to delete production batch: {str(e)}")
