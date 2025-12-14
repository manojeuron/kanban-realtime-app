from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from app.core.websocket_manager import ConnectionManager
from app.core.security import verify_ws_token

router = APIRouter()
manager = ConnectionManager()

@router.websocket("/ws/boards/{board_id}")
async def websocket_board(websocket: WebSocket, board_id: int):
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user_email = verify_ws_token(token)
    if not user_email:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(board_id, websocket)

    try:
        while True:
            # Keep connection alive (no incoming messages needed)
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(board_id, websocket)
