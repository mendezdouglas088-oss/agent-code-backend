from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.postgres import get_db
from app.schemas.session import (
    SessionCreate, SessionResponse, SessionDetailResponse,
    AgentInterventionResponse, ChatMessage
)
from app.services.session_service import SessionService
from app.services.project_service import ProjectService
from app.services.orchestrator import run_orchestration
from app.models.session import SessionStatus
from app.core.security import get_current_user
from app.models.user import User

router = APIRouter()


@router.post("/", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    data: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await ProjectService.get_by_id(db, data.project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proyecto no encontrado")
    ProjectService.check_ownership(project, current_user.id)
    return await SessionService.create(db, data)


@router.get("/project/{project_id}", response_model=list[SessionResponse])
async def list_sessions(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await ProjectService.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proyecto no encontrado")
    ProjectService.check_ownership(project, current_user.id)
    return await SessionService.get_by_project(db, project_id)


@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await SessionService.get_by_id(db, session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesión no encontrada")

    # Construir respuesta con nombres de agentes
    interventions = []
    for iv in session.interventions:
        iv_data = AgentInterventionResponse.model_validate(iv)
        if iv.agent:
            iv_data.agent_name = iv.agent.name
        interventions.append(iv_data)

    return SessionDetailResponse(
        id=session.id,
        title=session.title,
        status=session.status,
        project_id=session.project_id,
        created_at=session.created_at,
        updated_at=session.updated_at,
        interventions=interventions,
    )


@router.post("/chat", response_model=dict)
async def chat(
    message: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Endpoint REST de chat (alternativa al WebSocket).
    Crea una sesión nueva si session_id es None.
    Invoca el orquestador y devuelve la respuesta.
    """
    project = await ProjectService.get_by_id(db, message.project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proyecto no encontrado")
    ProjectService.check_ownership(project, current_user.id)

    # Crear o recuperar sesión
    if message.session_id:
        session = await SessionService.get_by_id(db, message.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Sesión no encontrada")
    else:
        session_data = SessionCreate(
            title=message.content[:80],
            project_id=message.project_id,
        )
        session = await SessionService.create(db, session_data)

    # Ejecutar orquestación
    try:
        response = await run_orchestration(db, session, project, message.content)
        await SessionService.update_status(db, session, SessionStatus.completed)
    except Exception as e:
        await SessionService.update_status(db, session, SessionStatus.error)
        raise HTTPException(status_code=500, detail=f"Error en orquestación: {e}")

    return {
        "session_id": session.id,
        "response": response,
        "project_id": project.id,
    }


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await SessionService.get_by_id(db, session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesión no encontrada")
    await SessionService.delete(db, session)
