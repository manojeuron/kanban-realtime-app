import os
import asyncio
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.models.attachment import Attachment
from app.models.card import Card
from app.dependencies import get_current_user
from app.models.user import User
from app.core.broadcast import broadcast_to_board

router = APIRouter(prefix="/api", tags=["Attachments"])

UPLOAD_DIR = "app/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

#POST /api/cards/1/attachments
@router.post("/cards/{card_id}/attachments")
def upload_attachment(
    card_id: int,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    
    card = session.get(Card, card_id)
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    file_path = f"{UPLOAD_DIR}/{card_id}_{file.filename}"

    with open(file_path, "wb") as f:
        f.write(file.file.read())

    attachment = Attachment(
        filename=file.filename,
        file_path=file_path,
        card_id=card_id,
    )

    # preserve fields in case we need to recreate
    orig_filename = attachment.filename
    orig_file_path = attachment.file_path
    session.add(attachment)

    try:
        from app.database import commit_with_retry
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    from sqlalchemy.exc import InvalidRequestError
    from sqlmodel import select
    try:
        session.refresh(attachment)
    except InvalidRequestError:
        attachment = session.exec(
            select(Attachment).where(Attachment.card_id == card_id).order_by(Attachment.id.desc())
        ).first()
        if attachment is None:
            # attempt to recreate
            try:
                new_att = Attachment(filename=orig_filename, file_path=orig_file_path, card_id=card_id)
                session.add(new_att)
                from app.database import commit_with_retry
                commit_with_retry(session)
                try:
                    session.refresh(new_att)
                    attachment = new_att
                except InvalidRequestError:
                    attachment = session.exec(
                        select(Attachment).where(Attachment.card_id == card_id).order_by(Attachment.id.desc())
                    ).first()
                    if attachment is None:
                        raise HTTPException(status_code=500, detail="Failed to retrieve created attachment")
            except Exception:
                raise HTTPException(status_code=500, detail="Failed to retrieve created attachment")

    # Broadcast attachment added (thread-safe scheduling)
    from app.core.broadcast import schedule_broadcast
    schedule_broadcast(
        card.column.board_id,
        "attachment_added",
        attachment.model_dump(),
    )

    return attachment

#GET /api/cards/{id}/attachments
@router.get("/cards/{card_id}/attachments")
def list_attachments(
    card_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return session.exec(
        select(Attachment).where(Attachment.card_id == card_id)
    ).all()


#GET /api/attachments/{id}
from fastapi.responses import FileResponse

@router.get("/attachments/{attachment_id}")
def get_attachment(
    attachment_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    attachment = session.get(Attachment, attachment_id)
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    return FileResponse(
        attachment.file_path,
        filename=attachment.filename
    )


#DELETE /api/attachments/{id}
@router.delete("/attachments/{attachment_id}")
def delete_attachment(
    attachment_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    attachment = session.get(Attachment, attachment_id)
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    card = session.get(Card, attachment.card_id)
    board_id = card.column.board_id if card else None

    if os.path.exists(attachment.file_path):
        os.remove(attachment.file_path)

    session.delete(attachment)

    try:
        from app.database import commit_with_retry
        commit_with_retry(session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Broadcast attachment deleted
    if board_id is not None:
        from app.core.broadcast import schedule_broadcast
        schedule_broadcast(
            board_id,
            "attachment_deleted",
            {"id": attachment.id, "card_id": attachment.card_id},
        )

    return {"detail": "Attachment deleted"}
