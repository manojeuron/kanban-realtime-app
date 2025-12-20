from typing import Optional
from sqlmodel import SQLModel

class Card(SQLModel):
    title: str
    description: str | None = None
    order: int
    column_id: int

class CardUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    order: Optional[int] = None
    column_id: Optional[int] = None
