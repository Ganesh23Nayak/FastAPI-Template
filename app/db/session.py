import logging
import time
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

logger = logging.getLogger(__name__)

# Health check cache: (result, timestamp); cache TTL in seconds
_health_cache_ttl = 10
_health_cache: tuple[bool, float] | None = None


engine = create_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    """Check if database connection is working (SQLAlchemy 2.x compatible)."""
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar()
            return result == 1
    except Exception as e:
        logger.warning("Database connection check failed: %s", e)
        return False


def get_cached_db_health() -> bool:
    """Return DB health, using a short-lived cache to avoid hitting DB on every health request."""
    global _health_cache
    now = time.monotonic()
    if _health_cache is not None and (now - _health_cache[1]) < _health_cache_ttl:
        return _health_cache[0]
    ok = check_db_connection()
    _health_cache = (ok, now)
    return ok



