from fastapi import APIRouter, Depends, HTTPException
import asyncio
from sqlmodel import Session, select
from app.database import get_session, commit_with_retry
from app.models import Column, Card
from app.core.broadcast import broadcast_to_board

router = APIRouter(tags=["Columns"])

@router.get("/api/boards/{board_id}/columns")
def get_columns(board_id: int, session: Session = Depends(get_session)):
    return session.exec(
        select(Column).where(Column.board_id == board_id)
    ).all()


@router.get("/api/columns/{column_id}/cards")
def get_cards_for_column(column_id: int, session: Session = Depends(get_session)):
    """Return cards for a given column (keeps the /api/columns/{id}/cards path used by the frontend)."""
    return session.exec(
        select(Card).where(Card.column_id == column_id)
    ).all()

@router.post("/api/boards/{board_id}/columns")
def create_column(
    board_id: int,
    column: Column,
    session: Session = Depends(get_session)
):
    # Verify board exists early to catch FK/constraint problems
    from app.models import Board
    board = session.get(Board, board_id)
    if not board:
        raise HTTPException(status_code=404, detail="Board not found")

    column.board_id = board_id
    # preserve original values in case we need to recreate after a rollback
    orig_title = column.title
    orig_order = column.order
    session.add(column)

    try:
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Query the DB to inspect what exists for this board immediately after commit — helpful for debugging
    from sqlmodel import select
    import logging
    logger = logging.getLogger("kanban.columns")
    post_rows = session.exec(select(Column).where(Column.board_id == board_id)).all()

    logger.info("post-commit columns for board %s: %s", board_id, len(post_rows))

    # Try to refresh the in-memory instance; if session rolled back earlier the instance may not be
    # persistent — handle by re-querying the DB for the newly created record. If not found, attempt to
    # re-create the record (re-adding and committing) to ensure the request succeeds despite transient
    # DB contention.
    from sqlalchemy.exc import InvalidRequestError

    try:
        session.refresh(column)
    except InvalidRequestError:
        logger.warning("Created Column instance not persistent; attempting to re-query")
        column = session.exec(
            select(Column)
            .where(Column.board_id == board_id)
            .order_by(Column.id.desc())
        ).first()
        if column is None:
            logger.info("No column found after commit; attempting to re-insert (orig_title=%s, orig_order=%s)", orig_title, orig_order)
            # Re-create the column record and commit again using preserved values
            new_column = Column(title=orig_title, order=orig_order or 0, board_id=board_id)
            session.add(new_column)
            try:
                commit_with_retry(session)
            except Exception as e:
                logger.exception("Failed to reinsert column")
                raise HTTPException(status_code=500, detail="Failed to retrieve or recreate created column")

            # After reinsertion, explicitly query for rows and log count (use both current and fresh sessions)
            post_rows_after_reinsert = session.exec(select(Column).where(Column.board_id == board_id)).all()
            with SessionLocal() as fresh_after:
                fresh_after_rows = fresh_after.exec(select(Column).where(Column.board_id == board_id)).all()

            logger.info("post-reinsert columns for board %s: %s (fresh: %s)", board_id, len(post_rows_after_reinsert), len(fresh_after_rows))

            # Refresh the new instance
            try:
                session.refresh(new_column)
                column = new_column
            except InvalidRequestError:
                column = session.exec(
                    select(Column)
                    .where(Column.board_id == board_id)
                    .order_by(Column.id.desc())
                ).first()
                if column is None:
                    # Provide some diagnostic detail in the error to help debugging
                    raise HTTPException(status_code=500, detail=f"Failed to retrieve created column (after commit: {len(post_rows)} rows; fresh: {len(fresh_rows)}; after reinsert: {len(post_rows_after_reinsert)} rows; fresh_after: {len(fresh_after_rows)})")

    # Broadcast column created (thread-safe scheduling)
    from app.core.broadcast import schedule_broadcast
    schedule_broadcast(
        column.board_id,
        "column_created",
        column.model_dump(),
    )

    return column

@router.patch("/api/columns/{id}")
def update_column(
    id: int,
    data: Column,
    session: Session = Depends(get_session)
):
    column = session.get(Column, id)
    if not column:
        return {"error": "Column not found"}

    column.title = data.title
    column.order = data.order

    try:
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    session.refresh(column)

    # Broadcast column updated
    asyncio.create_task(
        broadcast_to_board(
            column.board_id,
            "column_updated",
            column.model_dump(),
        )
    )

    return column

@router.delete("/api/columns/{id}")
def delete_column(id: int, session: Session = Depends(get_session)):
    column = session.get(Column, id)
    if not column:
        return {"error": "Column not found"}

    board_id = column.board_id
    session.delete(column)

    try:
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Broadcast column deleted
    asyncio.create_task(
        broadcast_to_board(
            board_id,
            "column_deleted",
            {"id": id},
        )
    )

    return {"ok": True}
