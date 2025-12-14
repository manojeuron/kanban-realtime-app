from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from pydantic import BaseModel

class ColumnCreate(BaseModel):
    title: str
    order: Optional[int] = 0


class Column(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    order: int

    board_id: int = Field(foreign_key="board.id")

    board: "Board" = Relationship(back_populates="columns")
    cards: List["Card"] = Relationship(back_populates="column")
