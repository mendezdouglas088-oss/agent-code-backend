from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, JSON, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from agent import Agent
from app.database.postgres import Base
from app.models.project import Project


class SessionStatus(str, enum.Enum):
    active = "active"
    completed = "completed"
    error = "error"


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        Enum(SessionStatus), nullable=False, default=SessionStatus.active
    )

    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relaciones
    project: Mapped[Project] = relationship("Project", back_populates="sessions")  # noqa: F821
    interventions: Mapped[list["AgentIntervention"]] = relationship(
        "AgentIntervention", back_populates="session", cascade="all, delete-orphan",
        order_by="AgentIntervention.created_at"
    )


class AgentIntervention(Base):
    """Registra cada intervención de un agente dentro de una sesión."""
    __tablename__ = "agent_interventions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    agent_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )

    # Orden de la intervención dentro de la sesión
    order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Mensaje de entrada que recibió el agente
    input_message: Mapped[str] = mapped_column(Text, nullable=True)

    # Respuesta generada por el agente
    output_message: Mapped[str] = mapped_column(Text, nullable=True)

    # Tool calls realizados (JSON array)
    tool_calls: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # Número de iteraciones consumidas
    iterations_used: Mapped[int] = mapped_column(Integer, default=0)

    # Estado de la intervención
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="completed")

    # Tokens utilizados
    tokens_used: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relaciones
    session: Mapped[Session] = relationship("Session", back_populates="interventions")
    agent: Mapped[Agent] = relationship("Agent", back_populates="interventions")  # noqa: F821
