from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from threading import Lock

db_write_lock = Lock()


DATABASE_URL = "sqlite:///./kanban.db"


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    pool_size=1,        # 🔥 ONE connection only
    max_overflow=0,
    pool_timeout=30,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,  # ensure SQLModel Session (provides .exec)
)

def get_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def commit_with_retry(session, retries: int = 5, base_sleep: float = 0.1):
    """Commit the SQLAlchemy session with a lock and a retry loop on sqlite "database is locked" errors.

    On PendingRollbackError (session in broken state), rollback the session, sleep briefly, and retry up to
    `retries` times. This helps recover from transient contention where the session was left in a broken
    state after a prior flush failed.
    """
    import logging
    from time import sleep
    from sqlalchemy.exc import OperationalError, PendingRollbackError

    logger = logging.getLogger("kanban.database")

    last_exc = None
    with db_write_lock:
        for i in range(retries):
            try:
                session.commit()
                return
            except PendingRollbackError as e:
                # Clear the broken transaction state and retry after a short pause.
                last_exc = e
                logger.warning("PendingRollbackError encountered during commit; rolling back and retrying (%s/%s)", i + 1, retries)
                try:
                    session.rollback()
                except Exception:
                    pass
                sleep(base_sleep * (i + 1))
                continue
            except OperationalError as e:
                last_exc = e
                # only retry on sqlite "database is locked" errors
                if "database is locked" in str(e):
                    logger.warning("OperationalError 'database is locked' encountered; retrying (%s/%s)", i + 1, retries)
                    sleep(base_sleep * (i + 1))
                    continue
                # non-lock operational errors should propagate
                session.rollback()
                raise
    # all retries failed
    logger.exception("commit_with_retry failed after %s retries", retries)
    session.rollback()
    raise last_exc if last_exc is not None else RuntimeError("Commit failed after retries")
