from datetime import datetime
from pydantic import BaseModel, field_validator


class ProjectCreate(BaseModel):
    """
    Se pasa el path del directorio del proyecto.
    El nombre se extrae del último componente del path (basename).
    """
    path: str

    @field_validator("path")
    @classmethod
    def path_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El path del proyecto no puede estar vacío")
        return v


class ProjectUpdate(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El nombre no puede estar vacío")
        return v


class ProjectResponse(BaseModel):
    id: int
    name: str
    path: str
    file_tree: dict
    owner_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectSummary(BaseModel):
    """Vista resumida para listados, sin el file_tree completo."""
    id: int
    name: str
    path: str
    owner_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
