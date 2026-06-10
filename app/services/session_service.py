from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.session import Session, AgentIntervention, SessionStatus
from app.schemas.session import SessionCreate


class SessionService:

    @staticmethod
    async def create(db: AsyncSession, data: SessionCreate) -> Session:
        session = Session(
            title=data.title,
            project_id=data.project_id,
            status=SessionStatus.active,
        )
        db.add(session)
        await db.flush()
        await db.refresh(session)
        return session

    @staticmethod
    async def get_by_id(db: AsyncSession, session_id: int) -> Session | None:
        result = await db.execute(
            select(Session)
            .options(selectinload(Session.interventions).selectinload(AgentIntervention.agent))
            .where(Session.id == session_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_project(db: AsyncSession, project_id: int) -> list[Session]:
        result = await db.execute(
            select(Session)
            .where(Session.project_id == project_id)
            .order_by(Session.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def add_intervention(
        db: AsyncSession,
        session_id: int,
        agent_id: int | None,
        input_message: str,
        output_message: str,
        tool_calls: list,
        iterations_used: int,
        tokens_used: dict,
        status: str = "completed",
    ) -> AgentIntervention:
        # Determinar el orden
        result = await db.execute(
            select(AgentIntervention)
            .where(AgentIntervention.session_id == session_id)
            .order_by(AgentIntervention.order.desc())
        )
        last = result.scalars().first()
        order = (last.order + 1) if last else 0

        intervention = AgentIntervention(
            session_id=session_id,
            agent_id=agent_id,
            order=order,
            input_message=input_message,
            output_message=output_message,
            tool_calls=tool_calls,
            iterations_used=iterations_used,
            tokens_used=tokens_used,
            status=status,
        )
        db.add(intervention)
        await db.flush()
        await db.refresh(intervention)
        return intervention

    @staticmethod
    async def update_status(
        db: AsyncSession, session: Session, status: SessionStatus
    ) -> Session:
        session.status = status
        await db.flush()
        await db.refresh(session)
        return session

    @staticmethod
    async def delete(db: AsyncSession, session: Session) -> None:
        await db.delete(session)
        await db.flush()
