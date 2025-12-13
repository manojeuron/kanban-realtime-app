from fastapi import FastAPI
from contextlib import asynccontextmanager
from sqlmodel import SQLModel

from app.database import engine
from app.routers.auth import router as auth_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Kanban Realtime API",
    lifespan=lifespan,
)

app.include_router(auth_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
