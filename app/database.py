from sqlalchemy import BigInteger, Integer, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import get_settings

settings = get_settings()

_engine_kwargs = {"pool_pre_ping": True, "echo": False}
if settings.is_sqlite:
    # FastAPI runs sync endpoints in a threadpool; allow the connection to be
    # shared across those threads.
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    _engine_kwargs["pool_recycle"] = 3600

engine = create_engine(settings.DATABASE_URL, **_engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Primary-key type: BIGINT on MySQL, INTEGER on SQLite (SQLite only
# auto-increments columns declared exactly as INTEGER PRIMARY KEY).
BigIntPK = BigInteger().with_variant(Integer(), "sqlite")


def create_all_tables() -> None:
    """Create any missing tables for the current models (never drops or alters)."""
    import app.models  # noqa: F401  (registers all ORM models on Base)

    Base.metadata.create_all(bind=engine, checkfirst=True)
