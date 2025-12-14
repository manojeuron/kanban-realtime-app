from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from app.database import get_session
from app.models import Card

from app.core.broadcast import broadcast_to_board

router = APIRouter(tags=["Cards"])

@router.post("/api/cards")
def create_card(card: Card, session: Session = Depends(get_session)):
    session.add(card)
    session.commit()
    session.refresh(card)
    
    import asyncio
    asyncio.create_task(
        broadcast_to_board(
            card.column.board_id,
            {
                "type": "card_created",
                "card": card.model_dump()
            }
        )
    )
    return card

@router.get("/api/columns/{id}/cards")
def get_cards(id: int, session: Session = Depends(get_session)):
    return session.exec(
        select(Card).where(Card.column_id == id)
    ).all()

@router.patch("/api/cards/{id}")
def update_card(
    id: int,
    data: Card,
    session: Session = Depends(get_session)
):
    card = session.get(Card, id)
    card.title = data.title
    card.description = data.description
    card.order = data.order
    session.commit()
    session.refresh(card)
    return card

@router.delete("/api/cards/{id}")
def delete_card(id: int, session: Session = Depends(get_session)):
    card = session.get(Card, id)
    session.delete(card)
    session.commit()
    return {"ok": True}
