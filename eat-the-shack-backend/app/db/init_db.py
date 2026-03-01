"""
Database initialization utilities
"""

from app.db.base import Base
from app.db.session import engine
from app.models.user import User  # noqa


async def init_db() -> None:
    """
    Initialize database by creating all tables.
    Import all models here to ensure they are registered with SQLAlchemy.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db() -> None:
    """
    Drop all database tables.
    Use with caution!
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
