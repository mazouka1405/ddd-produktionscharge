from fastapi import APIRouter, HTTPException, status, Query
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

from src.application.use_cases.create_production_batch import CreateProductionBatch
from src.application.use_cases.release_production_batch import ReleaseProductionBatch
from src.application.use_cases.lock_production_batch import LockProductionBatch
from src.application.use_cases.complete_production_batch import CompleteProductionBatch
from src.infrastructure.database.database import get_db
from src.infrastructure.repositories.sqlalchemy.produktionscharge_repository import (
    SQLAlchemyProduktionschargeRepository,
)
from src.domain.services.charge_number_generator import ChargeNumberGenerator
from src.domain.services.charge_status_transition_service import (
    ChargeStatusTransitionService,
)
from src.presentation.read_models.production_trends_analytics import (
    ProductionTrendsAnalytics,
)
from src.presentation.read_models.real_time_monitoring import RealTimeMonitoring


router = APIRouter(prefix="/production-batches")
analytics_router = APIRouter(prefix="/analytics")


class ProductionBatchCreateRequest(BaseModel):
    charge_number: str
    product_name: str
    quantity: int
    production_line: str


class ProductionBatchReleaseRequest(BaseModel):
    released_by: str


class ProductionBatchLockRequest(BaseModel):
    locked_by: str
    lock_reason: str


class ProductionBatchCompleteRequest(BaseModel):
    completed_by: str
    completion_notes: str
    archive_location: str | None = None


class ProductionBatchResponse(BaseModel):
    id: str
    charge_number: str
    status: str
    product_name: str
    quantity: int
    production_line: str
    created_at: str
    updated_at: str
    released_at: str | None = None
    released_by: str | None = None


class ErrorResponse(BaseModel):
    detail: str


@router.post(
    "/",
    response_model=ProductionBatchResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def create_production_batch(request: ProductionBatchCreateRequest):
    """Create a new production batch"""
    try:
        db = next(get_db())
        repository = SQLAlchemyProduktionschargeRepository(db)
        charge_generator = ChargeNumberGenerator()

        # Create use case and execute
        create_use_case = CreateProductionBatch(
            repository, None
        )  # TODO: Use proper event publisher
        batch = create_use_case.execute(request.dict())

        # Convert to response format
        return ProductionBatchResponse(
            id=batch.id,
            charge_number=str(batch.charge_number),
            status=batch.status.value,
            product_name=batch.product_name,
            quantity=batch.quantity,
            production_line=batch.production_line,
            created_at=batch.created_at.isoformat(),
            updated_at=batch.updated_at.isoformat(),
            released_at=batch.released_at.isoformat() if batch.released_at else None,
            released_by=batch.released_by,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/{charge_id}/lock",
    response_model=ProductionBatchResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def lock_production_batch(charge_id: str, request: ProductionBatchLockRequest):
    """Lock a production batch"""
    try:
        db = next(get_db())
        repository = SQLAlchemyProduktionschargeRepository(db)
        event_publisher = NullEventPublisher()  # TODO: Implement real event publisher
        status_transition_service = ChargeStatusTransitionService()

        # Create use case and execute
        lock_use_case = LockProductionBatch(
            repository, event_publisher, status_transition_service
        )
        batch = lock_use_case.execute(
            {
                "charge_number": charge_id,
                "locked_by": request.locked_by,
                "lock_reason": request.lock_reason,
            }
        )

        # Convert to response format
        return ProductionBatchResponse(
            id=batch.id,
            charge_number=str(batch.charge_number),
            status=batch.status.value,
            product_name=batch.product_name,
            quantity=batch.quantity,
            production_line=batch.production_line,
            created_at=batch.created_at.isoformat(),
            updated_at=batch.updated_at.isoformat(),
            released_at=getattr(batch, "released_at", None),
            released_by=getattr(batch, "released_by", None),
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/{charge_id}/complete",
    response_model=ProductionBatchResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def complete_production_batch(
    charge_id: str, request: ProductionBatchCompleteRequest
):
    """Complete a production batch"""
    try:
        db = next(get_db())
        repository = SQLAlchemyProduktionschargeRepository(db)
        event_publisher = NullEventPublisher()  # TODO: Implement real event publisher
        status_transition_service = ChargeStatusTransitionService()

        # Create use case and execute
        complete_use_case = CompleteProductionBatch(
            repository, event_publisher, status_transition_service
        )
        batch = complete_use_case.execute(
            {
                "charge_number": charge_id,
                "completed_by": request.completed_by,
                "completion_notes": request.completion_notes,
                "archive_location": request.archive_location,
            }
        )

        # Convert to response format
        return ProductionBatchResponse(
            id=batch.id,
            charge_number=str(batch.charge_number),
            status=batch.status.value,
            product_name=batch.product_name,
            quantity=batch.quantity,
            production_line=batch.production_line,
            created_at=batch.created_at.isoformat(),
            updated_at=batch.updated_at.isoformat(),
            released_at=getattr(batch, "released_at", None),
            released_by=getattr(batch, "released_by", None),
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get(
    "/",
    response_model=List[ProductionBatchResponse],
    responses={500: {"model": ErrorResponse}},
)
async def list_production_batches():
    """List all production batches"""
    try:
        # Test simple response first
        return []
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get(
    "/{charge_id}",
    response_model=ProductionBatchResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_production_batch(charge_id: str):
    """Get a production batch by charge number"""
    try:
        db = next(get_db())
        repository = SQLAlchemyProduktionschargeRepository(db)

        batch = repository.find_by_charge_number(charge_id)
        if not batch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Production batch not found",
            )

        # Convert to response format
        return ProductionBatchResponse(
            id=batch.id,
            charge_number=str(batch.charge_number),
            status=batch.status.value,
            product_name=batch.product_name,
            quantity=batch.quantity,
            production_line=batch.production_line,
            created_at=batch.created_at.isoformat(),
            updated_at=batch.updated_at.isoformat(),
            released_at=getattr(batch, "released_at", None),
            released_by=getattr(batch, "released_by", None),
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


# Analytics endpoints
class ProductionTrendResponse(BaseModel):
    date: str
    total_batches: int
    released_batches: int
    completed_batches: int
    locked_batches: int
    inspected_batches: int
    average_quantity: float
    production_lines: Dict[str, int]


class ProductionTrendsAnalyticsResponse(BaseModel):
    trends: List[ProductionTrendResponse]
    summary: Dict[str, Any]
    production_line_trends: Dict[str, List[ProductionTrendResponse]]


class RealTimeMonitoringResponse(BaseModel):
    system_health: Dict[str, Any]
    active_batches: List[Dict[str, Any]]
    production_lines: List[Dict[str, Any]]
    recent_activity: List[Dict[str, Any]]
    timestamp: str


@analytics_router.get(
    "/production-trends",
    response_model=ProductionTrendsAnalyticsResponse,
    responses={500: {"model": ErrorResponse}},
)
async def get_production_trends(
    days: int = Query(
        default=30, ge=1, le=365, description="Number of days to analyze"
    ),
):
    """Get production trends analytics with time-series data"""
    try:
        analytics = ProductionTrendsAnalytics()
        trends = analytics.get_trends(days)
        summary = analytics.get_summary_stats(days)
        production_line_trends = analytics.get_production_line_trends(days)

        # Convert to response format
        trend_responses = [
            ProductionTrendResponse(
                date=trend.date,
                total_batches=trend.total_batches,
                released_batches=trend.released_batches,
                completed_batches=trend.completed_batches,
                locked_batches=trend.locked_batches,
                inspected_batches=trend.inspected_batches,
                average_quantity=trend.average_quantity,
                production_lines=trend.production_lines,
            )
            for trend in trends
        ]

        # Convert production line trends to response format
        line_trend_responses = {}
        for line, line_trends in production_line_trends.items():
            line_trend_responses[line] = [
                ProductionTrendResponse(
                    date=trend.date,
                    total_batches=trend.total_batches,
                    released_batches=trend.released_batches,
                    completed_batches=trend.completed_batches,
                    locked_batches=trend.locked_batches,
                    inspected_batches=trend.inspected_batches,
                    average_quantity=trend.average_quantity,
                    production_lines=trend.production_lines,
                )
                for trend in line_trends
            ]

        return ProductionTrendsAnalyticsResponse(
            trends=trend_responses,
            summary=summary,
            production_line_trends=line_trend_responses,
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve production trends analytics",
        )


@analytics_router.get(
    "/real-time-monitoring",
    response_model=RealTimeMonitoringResponse,
    responses={500: {"model": ErrorResponse}},
)
async def get_real_time_monitoring():
    """Get real-time monitoring dashboard data"""
    try:
        monitoring = RealTimeMonitoring()
        dashboard_snapshot = monitoring.get_dashboard_snapshot()

        return RealTimeMonitoringResponse(**dashboard_snapshot)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve real-time monitoring data",
        )
