from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

# For local development, change 'user', 'password', and 'dbname' to match your local setup
DATABASE_URL = "postgresql+asyncpg://neondb_owner:npg_qF19PmrRKuBg@ep-long-math-atwldff8-pooler.c-9.us-east-1.aws.neon.tech/neondb"

# 1. Create the async engine (handles the connection pool)
engine = create_async_engine(DATABASE_URL, echo=True)

# 2. Create a session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)


# 3. Base class for our SQLAlchemy Models (the database tables)
class Base(DeclarativeBase):
    pass


# 4. Dependency injector for FastAPI routes
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
