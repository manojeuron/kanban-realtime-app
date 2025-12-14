from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from app.database import get_session
from app.models import Column

router = APIRouter(tags=["Columns"])

@router.get("/api/boards/{board_id}/columns")
def get_columns(board_id: int, session: Session = Depends(get_session)):
    return session.exec(
        select(Column).where(Column.board_id == board_id)
    ).all()

@router.post("/api/boards/{board_id}/columns")
def create_column(
    board_id: int,
    column: Column,
    session: Session = Depends(get_session)
):
    column.board_id = board_id
    session.add(column)
    session.commit()
    session.refresh(column)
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

    session.commit()
    session.refresh(column)
    return column

@router.delete("/api/columns/{id}")
def delete_column(id: int, session: Session = Depends(get_session)):
    column = session.get(Column, id)
    session.delete(column)
    session.commit()
    return {"ok": True}
