from fastapi import FastAPI
from contextlib import asynccontextmanager
from sqlmodel import SQLModel

from app.database import engine
from app.routers.auth import router as auth_router

from app.routers import boards, columns, cards, attachment

from app.routers import ws

@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Kanban Realtime API",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(boards.router)
app.include_router(columns.router)
app.include_router(cards.router)
app.include_router(attachment.router)
app.include_router(ws.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}
