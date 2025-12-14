import os
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.models.attachment import Attachment
from app.models.card import Card
from app.dependencies import get_current_user
from app.models.user import User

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

    session.add(attachment)
    session.commit()
    session.refresh(attachment)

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

    if os.path.exists(attachment.file_path):
        os.remove(attachment.file_path)

    session.delete(attachment)
    session.commit()

    return {"detail": "Attachment deleted"}
