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
        """Broadcast a JSON event to all active websockets for the board.

        Any per-socket send errors are caught so that a single faulty connection does not
        abort the whole broadcast. Faulty sockets are removed from the active list.
        """
        conns = list(self.active_connections.get(board_id, []))
        for ws in conns:
            try:
                await ws.send_json(event)
            except Exception as e:
                # best-effort: remove faulty websocket and continue
                try:
                    self.disconnect(board_id, ws)
                except Exception:
                    pass
                # log to the default logger so it shows in uvicorn output
                import logging
                logging.getLogger("kanban.websocket").exception("Error sending websocket message: %s", e)
