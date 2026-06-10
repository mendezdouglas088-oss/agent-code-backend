from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, Boolean, DateTime, JSON, Text, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.postgres import Base
from app.models.session import AgentIntervention


class AgentRole(str, enum.Enum):
    orchestrator = "orchestrator"
    backend_developer = "backend_developer"
    frontend_developer = "frontend_developer"
    architect = "architect"
    qa_engineer = "qa_engineer"
    security_reviewer = "security_reviewer"
    devops_engineer = "devops_engineer"
    database_specialist = "database_specialist"
    custom = "custom"


class AgentVisibility(str, enum.Enum):
    public = "public"
    private = "private"


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Identificación
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(
        Enum(AgentRole), nullable=False, default=AgentRole.custom
    )

    # Prompt y comportamiento
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(
        String(255), nullable=False, default="nvidia/nemotron-3-ultra-550b-a55b:free"
    )
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.2)
    max_iterations: Mapped[int] = mapped_column(Integer, nullable=False, default=5)

    # Capacidades y herramientas (JSON arrays)
    capabilities: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    allowed_tools: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # Schemas de entrada/salida
    input_schema: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    output_schema: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)

    # Permisos sobre archivos
    can_create_files: Mapped[bool] = mapped_column(Boolean, default=True)
    can_modify_files: Mapped[bool] = mapped_column(Boolean, default=True)
    can_delete_files: Mapped[bool] = mapped_column(Boolean, default=False)
    can_execute_commands: Mapped[bool] = mapped_column(Boolean, default=False)

    # Criterios de éxito y dependencias
    success_criteria: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    depends_on: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # Meta
    visibility: Mapped[str] = mapped_column(
        Enum(AgentVisibility), nullable=False, default=AgentVisibility.public
    )
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0.0")

    # Agente del sistema (no modificable por usuarios)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)

    # Propietario (null = agente del sistema)
    owner_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relación con intervenciones en sesiones
    interventions: Mapped[list[AgentIntervention]] = relationship(  # noqa: F821
        "AgentIntervention", back_populates="agent"
    )
