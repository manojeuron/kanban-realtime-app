import asyncio
import logging
from app.routers.ws import manager

logger = logging.getLogger("kanban.broadcast")

# Will be set at app startup to the main event loop so we can schedule coroutines from sync threads
_MAIN_LOOP = None

def set_loop(loop: asyncio.AbstractEventLoop):
    global _MAIN_LOOP
    _MAIN_LOOP = loop

async def broadcast_to_board(board_id: int, event: str, data: dict):
    logger.info("broadcasting to board %s event %s", board_id, event)
    await manager.broadcast(board_id, {
        "type": event,
        "payload": data
    })


def schedule_broadcast(board_id: int, event: str, data: dict):
    """Schedule a broadcast coroutine in a thread-safe manner.

    If called from an async context with a running loop, it will create a task on that loop.
    Otherwise it will submit the coroutine to the main loop stored via `set_loop` using
    run_coroutine_threadsafe. If no main loop is set, it falls back to running the coroutine
    with asyncio.run (blocking) as a last resort.
    """
    coro = broadcast_to_board(board_id, event, data)
    try:
        loop = asyncio.get_running_loop()
        logger.info("scheduling broadcast on running loop for board %s", board_id)
        loop.create_task(coro)
    except RuntimeError:
        # No running loop in this thread
        if _MAIN_LOOP is not None:
            logger.info("scheduling broadcast on main loop for board %s", board_id)
            asyncio.run_coroutine_threadsafe(coro, _MAIN_LOOP)
        else:
            logger.warning("No main loop set; running broadcast synchronously via asyncio.run")
            asyncio.run(coro)
