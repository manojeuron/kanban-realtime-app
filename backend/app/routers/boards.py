from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from app.database import get_session
from app.models import Board
from app.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/boards", tags=["Boards"])

@router.get("")
def get_boards(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user)
):
    return session.exec(
        select(Board).where(Board.owner_id == user.id)
    ).all()

@router.post("")
def create_board(
    board: Board,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user)
):
    board.owner_id = user.id
    session.add(board)
    session.commit()
    session.refresh(board)
    return board
