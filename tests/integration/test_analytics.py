import pytest
import json
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy import text

from src.main import app
from src.presentation.read_models.production_trends_analytics import (
    ProductionTrendsAnalytics,
    ProductionTrendData,
)
from src.presentation.read_models.real_time_monitoring import (
    RealTimeMonitoring,
    ActiveBatchData,
    ProductionLineStatus,
    SystemHealthMetrics,
)
from src.infrastructure.api.websocket.dashboard_updates import (
    ConnectionManager,
    DashboardWebSocketHandler,
)


client = TestClient(app)


class TestProductionTrendsAnalytics:
    """Test suite for ProductionTrendsAnalytics read model"""

    def setup_method(self):
        """Setup test environment"""
        self.analytics = ProductionTrendsAnalytics()

    @patch("src.presentation.read_models.production_trends_analytics.get_db")
    def test_get_trends_success(self, mock_get_db):
        """Test successful retrieval of production trends"""
        # Mock database response
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_rows = [
            Mock(
                date=datetime(2024, 1, 15),
                total_batches=10,
                released_batches=5,
                completed_batches=3,
                locked_batches=1,
                inspected_batches=4,
                average_quantity=150.5,
                production_line="Line A",
            ),
            Mock(
                date=datetime(2024, 1, 14),
                total_batches=8,
                released_batches=4,
                completed_batches=2,
                locked_batches=0,
                inspected_batches=3,
                average_quantity=200.0,
                production_line="Line B",
            ),
        ]

        mock_result = Mock()
        mock_result.fetchall.return_value = mock_rows
        mock_db.execute.return_value = mock_result

        # Execute test
        trends = self.analytics.get_trends(days=7)

        # Assertions
        assert len(trends) == 2
        assert isinstance(trends[0], ProductionTrendData)
        assert trends[0].date == "2024-01-15"
        assert trends[0].total_batches == 10
        assert trends[0].released_batches == 5
        assert trends[0].average_quantity == 150.5
        assert trends[0].production_lines == {"Line A": 10}

    @patch("src.presentation.read_models.production_trends_analytics.get_db")
    def test_get_trends_empty_result(self, mock_get_db):
        """Test trends retrieval with empty database"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_result = Mock()
        mock_result.fetchall.return_value = []
        mock_db.execute.return_value = mock_result

        trends = self.analytics.get_trends(days=7)

        assert trends == []

    @patch("src.presentation.read_models.production_trends_analytics.get_db")
    def test_get_summary_stats(self, mock_get_db):
        """Test summary statistics calculation"""
        # Mock get_trends method
        with patch.object(self.analytics, "get_trends") as mock_get_trends:
            mock_trends = [
                ProductionTrendData(
                    date="2024-01-15",
                    total_batches=10,
                    released_batches=5,
                    completed_batches=3,
                    locked_batches=1,
                    inspected_batches=4,
                    average_quantity=150.5,
                    production_lines={"Line A": 6, "Line B": 4},
                ),
                ProductionTrendData(
                    date="2024-01-14",
                    total_batches=8,
                    released_batches=4,
                    completed_batches=2,
                    locked_batches=0,
                    inspected_batches=3,
                    average_quantity=200.0,
                    production_lines={"Line A": 5, "Line C": 3},
                ),
            ]
            mock_get_trends.return_value = mock_trends

            summary = self.analytics.get_summary_stats(days=7)

            # Assertions
            assert summary["total_period_batches"] == 18
            assert summary["most_active_day"]["date"] == "2024-01-15"
            assert summary["most_active_day"]["batches"] == 10
            assert summary["most_active_production_line"]["line"] == "Line A"
            assert summary["most_active_production_line"]["batches"] == 11
            assert summary["average_daily_batches"] == 9.0
            assert summary["completion_rate"] == 27.78  # (3+2)/18 * 100

    @patch("src.presentation.read_models.production_trends_analytics.get_db")
    def test_get_summary_stats_empty(self, mock_get_db):
        """Test summary statistics with no data"""
        with patch.object(self.analytics, "get_trends") as mock_get_trends:
            mock_get_trends.return_value = []

            summary = self.analytics.get_summary_stats(days=7)

            assert summary["total_period_batches"] == 0
            assert summary["most_active_day"] is None
            assert summary["most_active_production_line"] is None
            assert summary["average_daily_batches"] == 0
            assert summary["completion_rate"] == 0


class TestRealTimeMonitoring:
    """Test suite for RealTimeMonitoring read model"""

    def setup_method(self):
        """Setup test environment"""
        self.monitoring = RealTimeMonitoring()

    @patch("src.presentation.read_models.real_time_monitoring.get_db")
    def test_get_active_batches(self, mock_get_db):
        """Test retrieval of active batches"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_rows = [
            Mock(
                id="1",
                charge_number="CH001",
                product_name="Product A",
                quantity=100,
                production_line="Line 1",
                status="freigegeben",
                created_at=datetime(2024, 1, 15, 10, 0, 0),
                updated_at=datetime(2024, 1, 15, 11, 0, 0),
                released_at=datetime(2024, 1, 15, 10, 30, 0),
                released_by="user1",
            )
        ]

        mock_result = Mock()
        mock_result.fetchall.return_value = mock_rows
        mock_db.execute.return_value = mock_result

        active_batches = self.monitoring.get_active_batches(limit=50)

        assert len(active_batches) == 1
        assert isinstance(active_batches[0], ActiveBatchData)
        assert active_batches[0].id == "1"
        assert active_batches[0].charge_number == "CH001"
        assert active_batches[0].status == "freigegeben"
        assert active_batches[0].released_by == "user1"

    @patch("src.presentation.read_models.real_time_monitoring.get_db")
    def test_get_production_line_status(self, mock_get_db):
        """Test production line status retrieval"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_rows = [
            Mock(
                production_line="Line 1",
                active_batches=5,
                total_quantity=500,
                avg_completion_time_minutes=120.5,
                erstellt_count=1,
                freigegeben_count=3,
                geprüft_count=1,
                gesperrt_count=0,
                last_activity=datetime(2024, 1, 15, 12, 0, 0),
            )
        ]

        mock_result = Mock()
        mock_result.fetchall.return_value = mock_rows
        mock_db.execute.return_value = mock_result

        line_statuses = self.monitoring.get_production_line_status()

        assert len(line_statuses) == 1
        assert isinstance(line_statuses[0], ProductionLineStatus)
        assert line_statuses[0].production_line == "Line 1"
        assert line_statuses[0].active_batches == 5
        assert line_statuses[0].total_quantity == 500
        assert line_statuses[0].average_completion_time == 120.5
        assert line_statuses[0].current_status_distribution["freigegeben"] == 3

    @patch("src.presentation.read_models.real_time_monitoring.get_db")
    def test_get_system_health_metrics_with_data(self, mock_get_db):
        """Test system health metrics with actual data"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_row = Mock(
            total_active=10,
            created_today=5,
            released_today=3,
            completed_today=2,
            avg_processing_time_minutes=45.5,
            locked_count=1,
            total_count=20,
        )

        mock_result = Mock()
        mock_result.fetchone.return_value = mock_row
        mock_db.execute.return_value = mock_result

        metrics = self.monitoring.get_system_health_metrics()

        assert isinstance(metrics, SystemHealthMetrics)
        assert metrics.total_active_batches == 10
        assert metrics.batches_created_today == 5
        assert metrics.batches_released_today == 3
        assert metrics.batches_completed_today == 2
        assert metrics.average_processing_time == 45.5
        assert metrics.error_rate == 5.0  # (1/20) * 100
        assert "cpu_usage" in metrics.system_load

    @patch("src.presentation.read_models.real_time_monitoring.get_db")
    def test_get_system_health_metrics_no_data(self, mock_get_db):
        """Test system health metrics with no data"""
        mock_db = Mock()
        mock_get_db.return_value = mock_db

        mock_result = Mock()
        mock_result.fetchone.return_value = None
        mock_db.execute.return_value = mock_result

        metrics = self.monitoring.get_system_health_metrics()

        assert isinstance(metrics, SystemHealthMetrics)
        assert metrics.total_active_batches == 0
        assert metrics.batches_created_today == 0
        assert metrics.batches_released_today == 0
        assert metrics.batches_completed_today == 0
        assert metrics.average_processing_time is None
        assert metrics.error_rate == 0.0

    def test_get_dashboard_snapshot(self):
        """Test complete dashboard snapshot"""
        with (
            patch.object(self.monitoring, "get_system_health_metrics") as mock_health,
            patch.object(self.monitoring, "get_active_batches") as mock_active,
            patch.object(self.monitoring, "get_production_line_status") as mock_lines,
            patch.object(self.monitoring, "get_recent_activity") as mock_activity,
        ):
            # Setup mocks
            mock_health.return_value = SystemHealthMetrics(
                total_active_batches=10,
                batches_created_today=5,
                batches_released_today=3,
                batches_completed_today=2,
                average_processing_time=45.5,
                error_rate=5.0,
                system_load={"cpu_usage": 50.0},
            )

            mock_active.return_value = [
                ActiveBatchData(
                    id="1",
                    charge_number="CH001",
                    product_name="Product A",
                    quantity=100,
                    production_line="Line 1",
                    status="freigegeben",
                    created_at="2024-01-15T10:00:00",
                    updated_at="2024-01-15T11:00:00",
                    released_at="2024-01-15T10:30:00",
                    released_by="user1",
                )
            ]

            mock_lines.return_value = [
                ProductionLineStatus(
                    production_line="Line 1",
                    active_batches=5,
                    total_quantity=500,
                    average_completion_time=120.5,
                    current_status_distribution={},
                    last_activity="2024-01-15T12:00:00",
                )
            ]

            mock_activity.return_value = [
                {
                    "id": "1",
                    "charge_number": "CH001",
                    "activity_type": "released",
                    "timestamp": "2024-01-15T10:30:00",
                }
            ]

            snapshot = self.monitoring.get_dashboard_snapshot()

            assert "system_health" in snapshot
            assert "active_batches" in snapshot
            assert "production_lines" in snapshot
            assert "recent_activity" in snapshot
            assert "timestamp" in snapshot
            assert snapshot["system_health"].total_active_batches == 10
            assert len(snapshot["active_batches"]) == 1
            assert len(snapshot["production_lines"]) == 1
            assert len(snapshot["recent_activity"]) == 1


class TestConnectionManager:
    """Test suite for WebSocket ConnectionManager"""

    def setup_method(self):
        """Setup test environment"""
        self.manager = ConnectionManager()

    @pytest.mark.asyncio
    async def test_connect_and_disconnect(self):
        """Test connecting and disconnecting WebSocket clients"""
        mock_websocket = AsyncMock()
        client_id = "test_client"

        # Test connection
        await self.manager.connect(mock_websocket, client_id)

        assert len(self.manager.active_connections) == 1
        assert mock_websocket in self.manager.active_connections
        assert client_id in [
            conn["client_id"] for conn in self.manager.connection_metadata.values()
        ]

        # Test disconnection
        self.manager.disconnect(mock_websocket)

        assert len(self.manager.active_connections) == 0
        assert mock_websocket not in self.manager.active_connections

    @pytest.mark.asyncio
    async def test_send_personal_message(self):
        """Test sending personal messages to specific clients"""
        mock_websocket = AsyncMock()
        client_id = "test_client"

        await self.manager.connect(mock_websocket, client_id)

        message = {"type": "test", "data": "Hello"}
        await self.manager.send_personal_message(message, mock_websocket)

        mock_websocket.send_text.assert_called_once_with(json.dumps(message))

    @pytest.mark.asyncio
    async def test_broadcast(self):
        """Test broadcasting messages to all connected clients"""
        mock_websocket1 = AsyncMock()
        mock_websocket2 = AsyncMock()

        await self.manager.connect(mock_websocket1, "client1")
        await self.manager.connect(mock_websocket2, "client2")

        message = {"type": "broadcast", "data": "Hello all"}
        await self.manager.broadcast(message)

        expected_message = json.dumps(message)
        mock_websocket1.send_text.assert_called_once_with(expected_message)
        mock_websocket2.send_text.assert_called_once_with(expected_message)

    def test_get_connection_stats(self):
        """Test retrieving connection statistics"""
        stats = self.manager.get_connection_stats()

        assert "total_connections" in stats
        assert "subscriptions" in stats
        assert "connections_details" in stats
        assert stats["total_connections"] == 0


class TestDashboardWebSocketHandler:
    """Test suite for DashboardWebSocketHandler"""

    def setup_method(self):
        """Setup test environment"""
        self.handler = DashboardWebSocketHandler()

    @pytest.mark.asyncio
    async def test_batch_update_broadcast(self):
        """Test broadcasting batch updates"""
        batch_data = {"id": "1", "charge_number": "CH001", "status": "freigegeben"}

        with patch(
            "src.infrastructure.api.websocket.dashboard_updates.manager"
        ) as mock_manager:
            mock_manager.broadcast_to_subscribers = AsyncMock()

            await self.handler.broadcast_batch_update(batch_data)

            mock_manager.broadcast_to_subscribers.assert_called_once()
            call_args = mock_manager.broadcast_to_subscribers.call_args[0]
            assert call_args[0]["type"] == "batch_update"
            assert call_args[0]["data"] == batch_data
            assert call_args[1] == "dashboard"

    @pytest.mark.asyncio
    async def test_system_alert_broadcast(self):
        """Test broadcasting system alerts"""
        alert_data = {
            "type": "warning",
            "message": "High error rate detected",
            "severity": "medium",
        }

        with patch(
            "src.infrastructure.api.websocket.dashboard_updates.manager"
        ) as mock_manager:
            mock_manager.broadcast_to_subscribers = AsyncMock()

            await self.handler.broadcast_system_alert(alert_data)

            mock_manager.broadcast_to_subscribers.assert_called_once()
            call_args = mock_manager.broadcast_to_subscribers.call_args[0]
            assert call_args[0]["type"] == "system_alert"
            assert call_args[0]["data"] == alert_data
            assert call_args[1] == "dashboard"


class TestAnalyticsEndpoints:
    """Test suite for analytics API endpoints"""

    @patch(
        "src.presentation.read_models.production_trends_analytics.ProductionTrendsAnalytics"
    )
    def test_production_trends_endpoint(self, mock_analytics_class):
        """Test GET /api/v1/analytics/production-trends endpoint"""
        mock_analytics = Mock()
        mock_analytics_class.return_value = mock_analytics

        # Setup mock data
        mock_trends = [
            ProductionTrendData(
                date="2024-01-15",
                total_batches=10,
                released_batches=5,
                completed_batches=3,
                locked_batches=1,
                inspected_batches=4,
                average_quantity=150.5,
                production_lines={"Line A": 10},
            )
        ]

        mock_summary = {
            "total_period_batches": 10,
            "most_active_day": {"date": "2024-01-15", "batches": 10},
            "most_active_production_line": {"line": "Line A", "batches": 10},
            "average_daily_batches": 10.0,
            "completion_rate": 30.0,
        }

        mock_analytics.get_trends.return_value = mock_trends
        mock_analytics.get_summary_stats.return_value = mock_summary
        mock_analytics.get_production_line_trends.return_value = {}

        response = client.get("/api/v1/analytics/production-trends?days=7")

        assert response.status_code == 200
        data = response.json()
        assert "trends" in data
        assert "summary" in data
        assert "production_line_trends" in data
        assert len(data["trends"]) == 1
        assert data["summary"]["total_period_batches"] == 10

    @patch("src.presentation.read_models.real_time_monitoring.RealTimeMonitoring")
    def test_real_time_monitoring_endpoint(self, mock_monitoring_class):
        """Test GET /api/v1/analytics/real-time-monitoring endpoint"""
        mock_monitoring = Mock()
        mock_monitoring_class.return_value = mock_monitoring

        # Setup mock data
        mock_snapshot = {
            "system_health": {"total_active_batches": 10, "error_rate": 5.0},
            "active_batches": [],
            "production_lines": [],
            "recent_activity": [],
            "timestamp": "2024-01-15T12:00:00",
        }

        mock_monitoring.get_dashboard_snapshot.return_value = mock_snapshot

        response = client.get("/api/v1/analytics/real-time-monitoring")

        assert response.status_code == 200
        data = response.json()
        assert "system_health" in data
        assert "active_batches" in data
        assert "production_lines" in data
        assert "recent_activity" in data
        assert "timestamp" in data
        assert data["system_health"]["total_active_batches"] == 10

    def test_production_trends_endpoint_validation(self):
        """Test query parameter validation for production trends endpoint"""
        # Test invalid days parameter
        response = client.get("/api/v1/analytics/production-trends?days=400")
        assert response.status_code == 422  # Validation error

        response = client.get("/api/v1/analytics/production-trends?days=0")
        assert response.status_code == 422  # Validation error

        # Test valid parameters
        with patch(
            "src.presentation.read_models.production_trends_analytics.ProductionTrendsAnalytics"
        ):
            response = client.get("/api/v1/analytics/production-trends?days=30")
            assert response.status_code == 200
