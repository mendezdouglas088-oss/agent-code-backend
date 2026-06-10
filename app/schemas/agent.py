from datetime import datetime
from pydantic import BaseModel
from app.models.agent import AgentRole, AgentVisibility


class AgentCreate(BaseModel):
    name: str
    description: str | None = None
    role: AgentRole = AgentRole.custom
    system_prompt: str
    model: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    temperature: float = 0.2
    max_iterations: int = 5
    capabilities: list[str] = []
    allowed_tools: list[str] = ["read_file", "write_file", "search_code"]
    input_schema: dict = {}
    output_schema: dict = {}
    can_create_files: bool = True
    can_modify_files: bool = True
    can_delete_files: bool = False
    can_execute_commands: bool = False
    success_criteria: list[str] = []
    depends_on: list[str] = []
    visibility: AgentVisibility = AgentVisibility.private
    tags: list[str] = []
    version: str = "1.0.0"


class AgentUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    system_prompt: str | None = None
    model: str | None = None
    temperature: float | None = None
    max_iterations: int | None = None
    capabilities: list[str] | None = None
    allowed_tools: list[str] | None = None
    can_create_files: bool | None = None
    can_modify_files: bool | None = None
    can_delete_files: bool | None = None
    can_execute_commands: bool | None = None
    success_criteria: list[str] | None = None
    depends_on: list[str] | None = None
    visibility: AgentVisibility | None = None
    tags: list[str] | None = None


class AgentResponse(BaseModel):
    id: int
    name: str
    description: str | None
    role: str
    system_prompt: str
    model: str
    temperature: float
    max_iterations: int
    capabilities: list
    allowed_tools: list
    input_schema: dict
    output_schema: dict
    can_create_files: bool
    can_modify_files: bool
    can_delete_files: bool
    can_execute_commands: bool
    success_criteria: list
    depends_on: list
    visibility: str
    tags: list
    version: str
    is_system: bool
    owner_id: int | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
