from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from app.core.websocket_manager import ConnectionManager
from app.core.security import verify_ws_token
import logging

logger = logging.getLogger("kanban.websocket")

router = APIRouter()
manager = ConnectionManager()

@router.websocket("/ws/boards/{board_id}")
async def websocket_board(websocket: WebSocket, board_id: int):
    token = websocket.query_params.get("token")

    logger.info(
        "WS connect attempt",
        extra={
            "board_id": board_id,
            "client": getattr(websocket, "client", None),
            "token_present": bool(token),
        },
    )

    if not token:
        logger.warning("WS connection rejected: missing token", extra={"board_id": board_id})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user_email = verify_ws_token(token)
    if not user_email:
        logger.warning("WS connection rejected: invalid token", extra={"board_id": board_id})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(board_id, websocket)
    logger.info("WS connected", extra={"board_id": board_id, "user": user_email})

    try:
        while True:
            # Keep connection alive (no incoming messages needed)
            await websocket.receive_text()
    except WebSocketDisconnect:
        logger.info("WS disconnected", extra={"board_id": board_id})
        manager.disconnect(board_id, websocket)
    except Exception as e:
        logger.exception("WS error", extra={"board_id": board_id, "error": str(e)})
        try:
            await websocket.close()
        except Exception:
            pass
