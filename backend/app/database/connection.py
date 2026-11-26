"""
Database connection pool and session management using SQLAlchemy 2.0 (async).
Provides separate engines for:
1. Admin operations (migrations, health checks, schema inspection).
2. Read-Only execution (for AI Text-to-SQL execution sandbox).
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import settings

Base = declarative_base()

# Connection string builders
def get_async_admin_url() -> str:
    # Uses app_admin / postgres credentials
    return f"postgresql+asyncpg://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"

def get_async_readonly_url() -> str:
    # Uses restricted analyst_readonly credentials
    return settings.DATABASE_URL or f"postgresql+asyncpg://analyst_readonly:readonly_secret_pass@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"

# Create async engine for general app & schema inspection
engine = create_async_engine(
    get_async_admin_url(),
    echo=False,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True
)

# Create session maker
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def get_db_session():
    """Dependency for yielding an async session."""
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()
