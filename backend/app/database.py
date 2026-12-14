
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings


# Membuat engine koneksi PostgreSQL
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)


# Membuat session database
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


# Base untuk model ORM
class Base(DeclarativeBase):
    pass


# Dependency database untuk FastAPI
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
