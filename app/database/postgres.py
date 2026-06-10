from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False, future=True)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


async def create_tables():
    """Crea todas las tablas y carga agentes por defecto."""
    async with engine.begin() as conn:
        from app.models import user, project, agent, session  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)

    # Seed de agentes por defecto
    async with AsyncSessionLocal() as db:
        from app.services.agent_service import AgentService
        await AgentService.seed_default_agents(db)


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
