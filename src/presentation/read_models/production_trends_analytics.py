from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from sqlalchemy import text
from src.infrastructure.database.database import get_db


@dataclass
class ProductionTrendData:
    """Single data point for production trends"""

    date: str
    total_batches: int
    released_batches: int
    completed_batches: int
    locked_batches: int
    inspected_batches: int
    average_quantity: float
    production_lines: Dict[str, int]


@dataclass
class ProductionTrendsAnalytics:
    """Read model for production trends analytics with time-series data"""

    def get_trends(self, days: int = 30) -> List[ProductionTrendData]:
        """Get production trends for the last N days"""
        db = next(get_db())

        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        query = text("""
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as total_batches,
                SUM(CASE WHEN status = 'freigegeben' THEN 1 ELSE 0 END) as released_batches,
                SUM(CASE WHEN status = 'abgeschlossen' THEN 1 ELSE 0 END) as completed_batches,
                SUM(CASE WHEN status = 'gesperrt' THEN 1 ELSE 0 END) as locked_batches,
                SUM(CASE WHEN status = 'geprüft' THEN 1 ELSE 0 END) as inspected_batches,
                AVG(quantity) as average_quantity,
                production_line
            FROM produktionschargen 
            WHERE created_at >= :start_date 
            GROUP BY DATE(created_at), production_line
            ORDER BY date DESC
        """)

        result = db.execute(query, {"start_date": start_date})
        rows = result.fetchall()

        # Group by date and aggregate across production lines
        daily_data = {}
        for row in rows:
            date_str = row.date.isoformat()
            if date_str not in daily_data:
                daily_data[date_str] = {
                    "total_batches": 0,
                    "released_batches": 0,
                    "completed_batches": 0,
                    "locked_batches": 0,
                    "inspected_batches": 0,
                    "quantities": [],
                    "production_lines": {},
                }

            daily_data[date_str]["total_batches"] += row.total_batches
            daily_data[date_str]["released_batches"] += row.released_batches
            daily_data[date_str]["completed_batches"] += row.completed_batches
            daily_data[date_str]["locked_batches"] += row.locked_batches
            daily_data[date_str]["inspected_batches"] += row.inspected_batches
            daily_data[date_str]["quantities"].append(row.average_quantity or 0)
            daily_data[date_str]["production_lines"][row.production_line] = (
                row.total_batches
            )

        # Convert to ProductionTrendData objects
        trends = []
        for date_str, data in sorted(daily_data.items(), reverse=True):
            avg_quantity = (
                sum(data["quantities"]) / len(data["quantities"])
                if data["quantities"]
                else 0
            )

            trends.append(
                ProductionTrendData(
                    date=date_str,
                    total_batches=data["total_batches"],
                    released_batches=data["released_batches"],
                    completed_batches=data["completed_batches"],
                    locked_batches=data["locked_batches"],
                    inspected_batches=data["inspected_batches"],
                    average_quantity=round(avg_quantity, 2),
                    production_lines=data["production_lines"],
                )
            )

        return trends

    def get_summary_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get summary statistics for the last N days"""
        trends = self.get_trends(days)

        if not trends:
            return {
                "total_period_batches": 0,
                "most_active_day": None,
                "most_active_production_line": None,
                "average_daily_batches": 0,
                "completion_rate": 0,
            }

        total_batches = sum(t.total_batches for t in trends)
        most_active_day = max(trends, key=lambda t: t.total_batches)

        # Find most active production line across all days
        production_line_counts = {}
        for trend in trends:
            for line, count in trend.production_lines.items():
                production_line_counts[line] = (
                    production_line_counts.get(line, 0) + count
                )

        most_active_production_line = (
            max(production_line_counts.items(), key=lambda x: x[1])
            if production_line_counts
            else None
        )
        average_daily_batches = total_batches / len(trends)

        total_completed = sum(t.completed_batches for t in trends)
        completion_rate = (
            (total_completed / total_batches * 100) if total_batches > 0 else 0
        )

        return {
            "total_period_batches": total_batches,
            "most_active_day": {
                "date": most_active_day.date,
                "batches": most_active_day.total_batches,
            },
            "most_active_production_line": {
                "line": most_active_production_line[0]
                if most_active_production_line
                else None,
                "batches": most_active_production_line[1]
                if most_active_production_line
                else 0,
            },
            "average_daily_batches": round(average_daily_batches, 2),
            "completion_rate": round(completion_rate, 2),
        }

    def get_production_line_trends(
        self, days: int = 30
    ) -> Dict[str, List[ProductionTrendData]]:
        """Get production trends broken down by production line"""
        db = next(get_db())

        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        query = text("""
            SELECT 
                DATE(created_at) as date,
                production_line,
                COUNT(*) as total_batches,
                SUM(CASE WHEN status = 'freigegeben' THEN 1 ELSE 0 END) as released_batches,
                SUM(CASE WHEN status = 'abgeschlossen' THEN 1 ELSE 0 END) as completed_batches,
                SUM(CASE WHEN status = 'gesperrt' THEN 1 ELSE 0 END) as locked_batches,
                SUM(CASE WHEN status = 'geprüft' THEN 1 ELSE 0 END) as inspected_batches,
                AVG(quantity) as average_quantity
            FROM produktionschargen 
            WHERE created_at >= :start_date 
            GROUP BY DATE(created_at), production_line
            ORDER BY date DESC, production_line
        """)

        result = db.execute(query, {"start_date": start_date})
        rows = result.fetchall()

        # Group by production line
        line_data = {}
        for row in rows:
            line = row.production_line
            if line not in line_data:
                line_data[line] = {}

            date_str = row.date.isoformat()
            line_data[line][date_str] = {
                "total_batches": row.total_batches,
                "released_batches": row.released_batches,
                "completed_batches": row.completed_batches,
                "locked_batches": row.locked_batches,
                "inspected_batches": row.inspected_batches,
                "average_quantity": row.average_quantity or 0,
                "production_lines": {line: row.total_batches},
            }

        # Convert to ProductionTrendData objects for each line
        line_trends = {}
        for line, data in line_data.items():
            trends = []
            for date_str, trend_data in sorted(data.items(), reverse=True):
                trends.append(
                    ProductionTrendData(
                        date=date_str,
                        total_batches=trend_data["total_batches"],
                        released_batches=trend_data["released_batches"],
                        completed_batches=trend_data["completed_batches"],
                        locked_batches=trend_data["locked_batches"],
                        inspected_batches=trend_data["inspected_batches"],
                        average_quantity=round(trend_data["average_quantity"], 2),
                        production_lines=trend_data["production_lines"],
                    )
                )
            line_trends[line] = trends

        return line_trends
