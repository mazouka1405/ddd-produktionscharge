import json
import asyncio
from typing import Dict, Any, List
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from src.presentation.read_models.real_time_monitoring import RealTimeMonitoring


class ConnectionManager:
    """Manages WebSocket connections for real-time dashboard updates"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_metadata[websocket] = {
            "client_id": client_id,
            "connected_at": datetime.now(),
            "last_activity": datetime.now(),
            "subscriptions": ["dashboard"],  # Default subscription
        }
        print(
            f"Client {client_id} connected. Total connections: {len(self.active_connections)}"
        )

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            client_id = self.connection_metadata.get(websocket, {}).get(
                "client_id", "unknown"
            )
            self.active_connections.remove(websocket)
            del self.connection_metadata[websocket]
            print(
                f"Client {client_id} disconnected. Total connections: {len(self.active_connections)}"
            )

    async def send_personal_message(
        self, message: Dict[str, Any], websocket: WebSocket
    ):
        """Send a message to a specific client"""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            print(f"Error sending message to client: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast a message to all connected clients"""
        if not self.active_connections:
            return

        message_text = json.dumps(message)
        disconnected_clients = []

        for connection in self.active_connections.copy():
            try:
                await connection.send_text(message_text)
                # Update last activity
                if connection in self.connection_metadata:
                    self.connection_metadata[connection]["last_activity"] = (
                        datetime.now()
                    )
            except Exception as e:
                print(f"Error broadcasting to client: {e}")
                disconnected_clients.append(connection)

        # Remove disconnected clients
        for client in disconnected_clients:
            self.disconnect(client)

    async def broadcast_to_subscribers(
        self, message: Dict[str, Any], subscription: str
    ):
        """Broadcast message to clients subscribed to a specific topic"""
        if not self.active_connections:
            return

        message_text = json.dumps(message)
        disconnected_clients = []

        for connection in self.active_connections.copy():
            metadata = self.connection_metadata.get(connection, {})
            if subscription in metadata.get("subscriptions", []):
                try:
                    await connection.send_text(message_text)
                    # Update last activity
                    if connection in self.connection_metadata:
                        self.connection_metadata[connection]["last_activity"] = (
                            datetime.now()
                        )
                except Exception as e:
                    print(f"Error broadcasting to subscriber: {e}")
                    disconnected_clients.append(connection)

        # Remove disconnected clients
        for client in disconnected_clients:
            self.disconnect(client)

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get statistics about current connections"""
        total_connections = len(self.active_connections)
        subscription_stats = {}

        for metadata in self.connection_metadata.values():
            for subscription in metadata.get("subscriptions", []):
                subscription_stats[subscription] = (
                    subscription_stats.get(subscription, 0) + 1
                )

        return {
            "total_connections": total_connections,
            "subscriptions": subscription_stats,
            "connections_details": [
                {
                    "client_id": metadata["client_id"],
                    "connected_at": metadata["connected_at"].isoformat(),
                    "last_activity": metadata["last_activity"].isoformat(),
                    "subscriptions": metadata["subscriptions"],
                }
                for metadata in self.connection_metadata.values()
            ],
        }


manager = ConnectionManager()


class DashboardWebSocketHandler:
    """WebSocket handler for dashboard updates"""

    def __init__(self):
        self.monitoring = RealTimeMonitoring()
        self._broadcast_task = None

    async def handle_websocket(self, websocket: WebSocket, client_id: str):
        """Handle WebSocket connection for a client"""
        await manager.connect(websocket, client_id)

        # Send initial dashboard snapshot
        try:
            initial_snapshot = self.monitoring.get_dashboard_snapshot()
            await manager.send_personal_message(
                {"type": "initial_snapshot", "data": initial_snapshot}, websocket
            )
        except Exception as e:
            print(f"Error sending initial snapshot: {e}")

        # Start periodic updates if not already running
        if self._broadcast_task is None:
            self._broadcast_task = asyncio.create_task(self._periodic_broadcast())

        try:
            while True:
                # Wait for client messages
                data = await websocket.receive_text()
                message = json.loads(data)
                await self._handle_client_message(websocket, message)

        except WebSocketDisconnect:
            manager.disconnect(websocket)
        except Exception as e:
            print(f"WebSocket error: {e}")
            manager.disconnect(websocket)
        finally:
            # Stop periodic updates if no more connections
            if not manager.active_connections and self._broadcast_task:
                self._broadcast_task.cancel()
                self._broadcast_task = None

    async def _handle_client_message(
        self, websocket: WebSocket, message: Dict[str, Any]
    ):
        """Handle messages from clients"""
        message_type = message.get("type")

        if message_type == "subscribe":
            # Handle subscription requests
            subscription = message.get("subscription", "dashboard")
            if websocket in manager.connection_metadata:
                current_subscriptions = manager.connection_metadata[websocket][
                    "subscriptions"
                ]
                if subscription not in current_subscriptions:
                    current_subscriptions.append(subscription)

                await manager.send_personal_message(
                    {"type": "subscription_confirmed", "subscription": subscription},
                    websocket,
                )

        elif message_type == "unsubscribe":
            # Handle unsubscription requests
            subscription = message.get("subscription", "dashboard")
            if websocket in manager.connection_metadata:
                current_subscriptions = manager.connection_metadata[websocket][
                    "subscriptions"
                ]
                if subscription in current_subscriptions:
                    current_subscriptions.remove(subscription)

                await manager.send_personal_message(
                    {"type": "unsubscription_confirmed", "subscription": subscription},
                    websocket,
                )

        elif message_type == "get_snapshot":
            # Send current dashboard snapshot
            try:
                snapshot = self.monitoring.get_dashboard_snapshot()
                await manager.send_personal_message(
                    {"type": "dashboard_snapshot", "data": snapshot}, websocket
                )
            except Exception as e:
                await manager.send_personal_message(
                    {"type": "error", "message": f"Failed to get snapshot: {str(e)}"},
                    websocket,
                )

        elif message_type == "get_connection_stats":
            # Send connection statistics
            stats = manager.get_connection_stats()
            await manager.send_personal_message(
                {"type": "connection_stats", "data": stats}, websocket
            )

    async def _periodic_broadcast(self):
        """Periodically broadcast dashboard updates"""
        while manager.active_connections:
            try:
                # Get current dashboard snapshot
                snapshot = self.monitoring.get_dashboard_snapshot()

                # Broadcast to all subscribers
                await manager.broadcast_to_subscribers(
                    {
                        "type": "dashboard_update",
                        "data": snapshot,
                        "timestamp": datetime.now().isoformat(),
                    },
                    "dashboard",
                )

                # Wait for next update (30 seconds)
                await asyncio.sleep(30)

            except Exception as e:
                print(f"Error in periodic broadcast: {e}")
                await asyncio.sleep(5)  # Wait before retrying

    async def broadcast_batch_update(self, batch_data: Dict[str, Any]):
        """Broadcast specific batch updates"""
        await manager.broadcast_to_subscribers(
            {
                "type": "batch_update",
                "data": batch_data,
                "timestamp": datetime.now().isoformat(),
            },
            "dashboard",
        )

    async def broadcast_system_alert(self, alert_data: Dict[str, Any]):
        """Broadcast system alerts"""
        await manager.broadcast_to_subscribers(
            {
                "type": "system_alert",
                "data": alert_data,
                "timestamp": datetime.now().isoformat(),
            },
            "dashboard",
        )


# Global handler instance
dashboard_handler = DashboardWebSocketHandler()
