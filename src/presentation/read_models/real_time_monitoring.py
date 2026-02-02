from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from sqlalchemy import text
from src.infrastructure.database.database import get_db


@dataclass
class ActiveBatchData:
    """Data for currently active production batches"""

    id: str
    charge_number: str
    product_name: str
    quantity: int
    production_line: str
    status: str
    created_at: str
    updated_at: str
    released_at: Optional[str]
    released_by: Optional[str]


@dataclass
class ProductionLineStatus:
    """Real-time status of a production line"""

    production_line: str
    active_batches: int
    total_quantity: int
    average_completion_time: Optional[float]
    current_status_distribution: Dict[str, int]
    last_activity: Optional[str]


@dataclass
class SystemHealthMetrics:
    """System health and performance metrics"""

    total_active_batches: int
    batches_created_today: int
    batches_released_today: int
    batches_completed_today: int
    average_processing_time: Optional[float]
    error_rate: float
    system_load: Dict[str, Any]


@dataclass
class RealTimeMonitoring:
    """Read model for real-time monitoring and dashboard updates"""

    def get_active_batches(self, limit: int = 100) -> List[ActiveBatchData]:
        """Get currently active production batches"""
        db = next(get_db())

        query = text("""
            SELECT 
                id,
                charge_number,
                product_name,
                quantity,
                production_line,
                status,
                created_at,
                updated_at,
                released_at,
                released_by
            FROM produktionschargen 
            WHERE status IN ('erstellt', 'freigegeben', 'geprüft')
            ORDER BY updated_at DESC
            LIMIT :limit
        """)

        result = db.execute(query, {"limit": limit})
        rows = result.fetchall()

        active_batches = []
        for row in rows:
            active_batches.append(
                ActiveBatchData(
                    id=row.id,
                    charge_number=row.charge_number,
                    product_name=row.product_name,
                    quantity=row.quantity,
                    production_line=row.production_line,
                    status=row.status,
                    created_at=row.created_at.isoformat(),
                    updated_at=row.updated_at.isoformat(),
                    released_at=row.released_at.isoformat()
                    if row.released_at
                    else None,
                    released_by=row.released_by,
                )
            )

        return active_batches

    def get_production_line_status(self) -> List[ProductionLineStatus]:
        """Get real-time status for all production lines"""
        db = next(get_db())

        query = text("""
            SELECT 
                production_line,
                COUNT(*) as active_batches,
                SUM(quantity) as total_quantity,
                AVG(CASE 
                    WHEN status = 'abgeschlossen' 
                    THEN (julianday(updated_at) - julianday(created_at)) * 24 * 60 
                    ELSE NULL 
                END) as avg_completion_time_minutes,
                COUNT(CASE WHEN status = 'erstellt' THEN 1 END) as erstellt_count,
                COUNT(CASE WHEN status = 'freigegeben' THEN 1 END) as freigegeben_count,
                COUNT(CASE WHEN status = 'geprüft' THEN 1 END) as geprüft_count,
                COUNT(CASE WHEN status = 'gesperrt' THEN 1 END) as gesperrt_count,
                MAX(updated_at) as last_activity
            FROM produktionschargen 
            WHERE status IN ('erstellt', 'freigegeben', 'geprüft', 'gesperrt')
            GROUP BY production_line
            ORDER BY active_batches DESC
        """)

        result = db.execute(query)
        rows = result.fetchall()

        line_statuses = []
        for row in rows:
            status_distribution = {
                "erstellt": row.erstellt_count,
                "freigegeben": row.freigegeben_count,
                "geprüft": row.geprüft_count,
                "gesperrt": row.gesperrt_count,
            }

            line_statuses.append(
                ProductionLineStatus(
                    production_line=row.production_line,
                    active_batches=row.active_batches,
                    total_quantity=row.total_quantity or 0,
                    average_completion_time=row.avg_completion_time_minutes,
                    current_status_distribution=status_distribution,
                    last_activity=row.last_activity.isoformat()
                    if row.last_activity
                    else None,
                )
            )

        return line_statuses

    def get_system_health_metrics(self) -> SystemHealthMetrics:
        """Get system health and performance metrics"""
        db = next(get_db())

        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        query = text("""
            SELECT 
                COUNT(CASE WHEN status IN ('erstellt', 'freigegeben', 'geprüft', 'gesperrt') THEN 1 END) as total_active,
                COUNT(CASE WHEN DATE(created_at) = DATE('now') THEN 1 END) as created_today,
                COUNT(CASE WHEN status = 'freigegeben' AND DATE(released_at) = DATE('now') THEN 1 END) as released_today,
                COUNT(CASE WHEN status = 'abgeschlossen' AND DATE(updated_at) = DATE('now') THEN 1 END) as completed_today,
                AVG(CASE 
                    WHEN status = 'abgeschlossen' 
                    THEN (julianday(updated_at) - julianday(created_at)) * 24 * 60 
                    ELSE NULL 
                END) as avg_processing_time_minutes,
                COUNT(CASE WHEN status = 'gesperrt' THEN 1 END) as locked_count,
                COUNT(*) as total_count
            FROM produktionschargen
        """)

        result = db.execute(query)
        row = result.fetchone()

        if not row:
            return SystemHealthMetrics(
                total_active_batches=0,
                batches_created_today=0,
                batches_released_today=0,
                batches_completed_today=0,
                average_processing_time=None,
                error_rate=0.0,
                system_load={
                    "cpu_usage": 0.0,
                    "memory_usage": 0.0,
                    "database_connections": 0,
                    "api_requests_per_minute": 0,
                },
            )

        error_rate = (
            (row.locked_count / row.total_count * 100)
            if row.total_count and row.total_count > 0
            else 0
        )

        # Simulate system load metrics (in real implementation, these would come from actual monitoring)
        system_load = {
            "cpu_usage": 45.2,  # placeholder
            "memory_usage": 62.8,  # placeholder
            "database_connections": 8,  # placeholder
            "api_requests_per_minute": 124,  # placeholder
        }

        return SystemHealthMetrics(
            total_active_batches=row.total_active or 0,
            batches_created_today=row.created_today or 0,
            batches_released_today=row.released_today or 0,
            batches_completed_today=row.completed_today or 0,
            average_processing_time=row.avg_processing_time_minutes,
            error_rate=round(error_rate, 2),
            system_load=system_load,
        )

    def get_recent_activity(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent system activity"""
        db = next(get_db())

        query = text(
            """
            SELECT 
                id,
                charge_number,
                product_name,
                production_line,
                status,
                created_at,
                updated_at,
                released_at,
                released_by,
                CASE 
                    WHEN status = 'freigegeben' AND released_at IS NOT NULL THEN 'released'
                    WHEN status = 'abgeschlossen' THEN 'completed'
                    WHEN status = 'gesperrt' THEN 'locked'
                    WHEN status = 'geprüft' THEN 'inspected'
                    ELSE 'created'
                END as activity_type
            FROM produktionschargen 
            WHERE updated_at >= datetime('now', '-{hours} hours')
            ORDER BY updated_at DESC
            LIMIT 50
        """.format(hours=hours)
        )

        result = db.execute(query)
        rows = result.fetchall()

        recent_activity = []
        for row in rows:
            recent_activity.append(
                {
                    "id": row.id,
                    "charge_number": row.charge_number,
                    "product_name": row.product_name,
                    "production_line": row.production_line,
                    "status": row.status,
                    "activity_type": row.activity_type,
                    "timestamp": row.updated_at.isoformat(),
                    "released_at": row.released_at.isoformat()
                    if row.released_at
                    else None,
                    "released_by": row.released_by,
                }
            )

        return recent_activity

    def get_dashboard_snapshot(self) -> Dict[str, Any]:
        """Get complete dashboard snapshot for real-time monitoring"""
        return {
            "system_health": self.get_system_health_metrics(),
            "active_batches": self.get_active_batches(limit=20),
            "production_lines": self.get_production_line_status(),
            "recent_activity": self.get_recent_activity(hours=6),
            "timestamp": datetime.now().isoformat(),
        }
