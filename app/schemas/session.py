from datetime import datetime
from pydantic import BaseModel
from app.models.session import SessionStatus


class SessionCreate(BaseModel):
    title: str | None = None
    project_id: int


class SessionResponse(BaseModel):
    id: int
    title: str | None
    status: str
    project_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AgentInterventionResponse(BaseModel):
    id: int
    session_id: int
    agent_id: int | None
    order: int
    input_message: str | None
    output_message: str | None
    tool_calls: list
    iterations_used: int
    status: str
    tokens_used: dict | None
    created_at: datetime
    agent_name: str | None = None

    model_config = {"from_attributes": True}


class SessionDetailResponse(BaseModel):
    id: int
    title: str | None
    status: str
    project_id: int
    created_at: datetime
    updated_at: datetime
    interventions: list[AgentInterventionResponse] = []

    model_config = {"from_attributes": True}


class ChatMessage(BaseModel):
    """Mensaje de chat enviado via WebSocket o REST."""
    content: str
    session_id: int | None = None   # None => crea sesión nueva
    project_id: int
