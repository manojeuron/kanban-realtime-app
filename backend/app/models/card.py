from typing import Optional
from sqlmodel import SQLModel, Field, Relationship

class Card(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: Optional[str] = None
    order: int

    column_id: int = Field(foreign_key="column.id")

    column: "Column" = Relationship(back_populates="cards")
