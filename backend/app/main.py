from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlmodel import SQLModel
from app.database import engine
from sqlalchemy import text
from app.routers.auth import router as auth_router
from app.routers.boards import router as boards_router
from app.routers.columns import router as columns_router
from app.routers.cards import router as cards_router
from app.routers.attachment import router as attachment_router
from app.routers.ws import router as ws_router



@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    # Save the main event loop for scheduling broadcasts from sync endpoints
    import asyncio
    from app.core.broadcast import set_loop
    set_loop(asyncio.get_running_loop())
    yield


app = FastAPI(
    title="Kanban Realtime API",
    lifespan=lifespan,
)

@app.on_event("startup")
def enable_sqlite_wal():
    with engine.connect() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL;"))
        conn.execute(text("PRAGMA busy_timeout=5000;"))  # wait instead of crash
# CORS
# Allow local dev origins (vite may run on 5173 or 5174)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])
app.include_router(boards_router, prefix="/api/boards", tags=["Boards"])
app.include_router(columns_router, tags=["Columns"])
app.include_router(cards_router, prefix="/api/cards", tags=["Cards"])
app.include_router(attachment_router, tags=["Attachments"])
app.include_router(ws_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
