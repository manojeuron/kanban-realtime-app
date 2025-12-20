from fastapi import APIRouter, Depends, HTTPException
import asyncio
from sqlmodel import Session, select
from app.database import get_session
from app.models import Card
from app.schemas import card
from app.core.broadcast import broadcast_to_board


router = APIRouter(tags=["Cards"])

@router.post("")
async def create_card(card: Card, session: Session = Depends(get_session)):
    card = Card(**card.model_dump())
    # preserve original fields in case we have to recreate after rollback
    orig_title = card.title
    orig_description = getattr(card, 'description', None)
    orig_order = getattr(card, 'order', None)
    orig_column_id = getattr(card, 'column_id', None)
    session.add(card)

    try:
        from app.database import commit_with_retry
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    from sqlalchemy.exc import InvalidRequestError
    from sqlmodel import select
    try:
        session.refresh(card)
    except InvalidRequestError:
        # Re-query and if not found re-create using preserved values
        card = session.exec(
            select(Card)
            .where(Card.column_id == orig_column_id)
            .order_by(Card.id.desc())
        ).first()
        if card is None:
            try:
                new_card = Card(title=orig_title, description=orig_description, order=orig_order or 0, column_id=orig_column_id)
                session.add(new_card)
                from app.database import commit_with_retry
                commit_with_retry(session)
                try:
                    session.refresh(new_card)
                    card = new_card
                except InvalidRequestError:
                    card = session.exec(
                        select(Card)
                        .where(Card.column_id == orig_column_id)
                        .order_by(Card.id.desc())
                    ).first()
                    if card is None:
                        raise HTTPException(status_code=500, detail="Failed to retrieve created card")
            except Exception:
                raise HTTPException(status_code=500, detail="Failed to retrieve created card")

    # Broadcast card created (thread-safe scheduling)
    from app.core.broadcast import schedule_broadcast
    schedule_broadcast(
        card.column.board_id,
        "card_created",
        card.model_dump(),
    )
    return card

@router.get("/{id}/cards")
def get_cards(id: int, session: Session = Depends(get_session)):
    return session.exec(
        select(Card).where(Card.column_id == id)
    ).all()

@router.patch("/{id}")
def update_card(
    id: int,
    data: card.CardUpdate,
    session: Session = Depends(get_session),
):
    import logging
    logger = logging.getLogger("kanban.cards")
    logger.info("update_card called", extra={"id": id, "data": data.model_dump()})
    card = session.get(Card, id)
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    board_id = card.column.board_id

    if data.title is not None:
        card.title = data.title
    if data.description is not None:
        card.description = data.description
    if data.order is not None:
        card.order = data.order
    if data.column_id is not None:
        card.column_id = data.column_id

    try:
        from app.database import commit_with_retry
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Refresh persisted state and re-evaluate board_id (in case column changed)
    from sqlalchemy.exc import InvalidRequestError
    from sqlmodel import select
    try:
        session.refresh(card)
    except InvalidRequestError:
        card = session.exec(select(Card).where(Card.id == id)).first()
        if card is None:
            raise HTTPException(status_code=500, detail="Failed to retrieve updated card")

    # Recompute board_id from the card's column relationship
    board_id = card.column.board_id

    # Log persisted state
    import logging
    logger = logging.getLogger("kanban.cards")
    logger.info("card persisted state after update", extra={"card": card.model_dump()})

    # Broadcast the updated card state (thread-safe scheduling)
    from app.core.broadcast import schedule_broadcast
    schedule_broadcast(
        board_id=board_id,
        event="card_updated",
        data=card.model_dump(),
    )

    return card


@router.delete("/{id}")
def delete_card(id: int, session: Session = Depends(get_session)):
    card = session.get(Card, id)
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    board_id = card.column.board_id

    session.delete(card)
    try:
        from app.database import commit_with_retry
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Broadcast card deleted
    from app.core.broadcast import schedule_broadcast
    schedule_broadcast(
        board_id,
        "card_deleted",
        {"id": id},
    )

    return {"ok": True}
