from pydantic import BaseModel
from datetime import datetime, timezone

class AttachmentResponse(BaseModel):
    id: int
    filename: str
    card_id: int
    created_at: datetime
