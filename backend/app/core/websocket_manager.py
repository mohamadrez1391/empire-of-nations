"""WebSocket connection manager for real-time events."""
import json
import logging
from typing import Dict, Set
from fastapi import WebSocket

logger = logging.getLogger("eon.websocket")


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, world_id: int):
        await websocket.accept()
        if world_id not in self.active_connections:
            self.active_connections[world_id] = set()
        self.active_connections[world_id].add(websocket)
        logger.info(f"WebSocket connected: world={world_id}, total={len(self.active_connections[world_id])}")

    def disconnect(self, websocket: WebSocket, world_id: int):
        if world_id in self.active_connections:
            self.active_connections[world_id].discard(websocket)
            if not self.active_connections[world_id]:
                del self.active_connections[world_id]
            logger.info(f"WebSocket disconnected: world={world_id}")

    async def broadcast(self, world_id: int, message: dict):
        if world_id in self.active_connections:
            dead = []
            for ws in self.active_connections[world_id]:
                try:
                    await ws.send_json(message)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self.active_connections[world_id].discard(ws)

    async def broadcast_turn_advance(self, world_id: int, new_turn: int):
        await self.broadcast(world_id, {
            "type": "turn_advance",
            "world_id": world_id,
            "new_turn": new_turn,
        })

    async def broadcast_event(self, world_id: int, event_type: str, message: str, payload: dict = None):
        await self.broadcast(world_id, {
            "type": "event",
            "world_id": world_id,
            "event_type": event_type,
            "message": message,
            "payload": payload,
        })

    async def broadcast_attack(self, world_id: int, attacker_name: str, defender_name: str, winner_name: str):
        await self.broadcast(world_id, {
            "type": "attack",
            "world_id": world_id,
            "attacker": attacker_name,
            "defender": defender_name,
            "winner": winner_name,
        })

    async def broadcast_trade(self, world_id: int, buyer_name: str, seller_name: str, resource: str, quantity: int):
        await self.broadcast(world_id, {
            "type": "trade",
            "world_id": world_id,
            "buyer": buyer_name,
            "seller": seller_name,
            "resource": resource,
            "quantity": quantity,
        })

    def get_connected_worlds(self) -> list[int]:
        return list(self.active_connections.keys())

    def get_world_connection_count(self, world_id: int) -> int:
        return len(self.active_connections.get(world_id, set()))


manager = ConnectionManager()
