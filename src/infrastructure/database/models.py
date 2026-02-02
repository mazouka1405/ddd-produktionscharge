from sqlalchemy import Column, String, Integer, DateTime
from sqlalchemy.ext.declarative import declarative_base

from src.infrastructure.database.database import Base


class ProduktionschargeModel(Base):
    """SQLAlchemy model for Produktionscharge table"""

    __tablename__ = "produktionscharge"

    id = Column(String(36), primary_key=True)
    charge_number = Column(String(50), unique=True, nullable=False)
    product_name = Column(String(200), nullable=False)
    quantity = Column(Integer, nullable=False)
    production_line = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="erstellt")
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    released_at = Column(DateTime, nullable=True)
    released_by = Column(String(100), nullable=True)
    locked_at = Column(DateTime, nullable=True)
    locked_by = Column(String(100), nullable=True)
    lock_reason = Column(String(500), nullable=True)
    completed_at = Column(DateTime, nullable=True)
    completed_by = Column(String(100), nullable=True)
    completion_notes = Column(String(1000), nullable=True)
    archive_location = Column(String(200), nullable=True)
    archive_date = Column(DateTime, nullable=True)
