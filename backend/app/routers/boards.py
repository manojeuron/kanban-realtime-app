from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.database import get_session, commit_with_retry
from app.models import Board
from app.dependencies import get_current_user
from app.models.user import User

router = APIRouter(tags=["Boards"])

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
    # preserve original values in case we need to recreate after a rollback
    orig_name = board.name
    session.add(board)

    try:
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    from sqlalchemy.exc import InvalidRequestError
    from sqlmodel import select
    try:
        session.refresh(board)
    except InvalidRequestError:
        board = session.exec(
            select(Board).where(Board.owner_id == user.id).order_by(Board.id.desc())
        ).first()
        if board is None:
            # Recreate using preserved values
            try:
                new_board = Board(name=orig_name, owner_id=user.id)
                session.add(new_board)
                commit_with_retry(session)
                session.refresh(new_board)
                board = new_board
            except Exception:
                raise HTTPException(status_code=500, detail="Failed to retrieve created board")

    return board
