from sqlmodel import SQLModel, Field
from datetime import datetime, timezone
from typing import Optional

class Attachment(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    filename: str
    file_path: str
    card_id: int = Field(foreign_key="card.id")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
