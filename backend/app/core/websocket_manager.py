from fastapi import WebSocket
from collections import defaultdict
from typing import Dict, List

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, List[WebSocket]] = defaultdict(list)

    async def connect(self, board_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[board_id].append(websocket)

    def disconnect(self, board_id: int, websocket: WebSocket):
        if websocket in self.active_connections[board_id]:
            self.active_connections[board_id].remove(websocket)

    async def broadcast(self, board_id: int, event: dict):
        for ws in self.active_connections.get(board_id, []):
            await ws.send_json(event)
