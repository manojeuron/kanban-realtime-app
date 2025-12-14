from app.routers.ws import manager

async def broadcast_to_board(board_id: int, event: dict):
    await manager.broadcast(board_id, event)
