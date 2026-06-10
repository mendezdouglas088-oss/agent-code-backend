"""
WebSocket para chat en tiempo real con el orquestador multi-agente.

Flujo:
1. Cliente conecta con token JWT: ws://host/ws/chat/{project_id}?token=...
2. Servidor valida token y carga el proyecto.
3. Cliente envía mensajes JSON: {"content": "...", "session_id": null}
4. Servidor procesa con el orquestador y emite la respuesta.
"""
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt

from app.core.config import settings
from app.database.postgres import get_db, AsyncSessionLocal
from app.services.user_service import UserService
from app.services.project_service import ProjectService
from app.services.session_service import SessionService
from app.services.orchestrator import run_orchestration
from app.models.session import SessionStatus
from app.schemas.session import SessionCreate

router = APIRouter()


async def _get_user_from_token(token: str, db: AsyncSession):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            return None
        return await UserService.get_by_id(db, int(user_id))
    except JWTError:
        return None


@router.websocket("/chat/{project_id}")
async def websocket_chat(
    websocket: WebSocket,
    project_id: int,
    token: str = Query(...),
):
    async with AsyncSessionLocal() as db:
        # Autenticación
        user = await _get_user_from_token(token, db)
        if not user:
            await websocket.close(code=4001, reason="Token inválido")
            return

        # Validar acceso al proyecto
        project = await ProjectService.get_by_id(db, project_id)
        if not project or project.owner_id != user.id:
            await websocket.close(code=4003, reason="Proyecto no encontrado o sin acceso")
            return

        await websocket.accept()
        await websocket.send_json({
            "type": "connected",
            "project": project.name,
            "user": user.username,
        })

        current_session = None

        try:
            while True:
                raw = await websocket.receive_text()
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    await websocket.send_json({"type": "error", "message": "JSON inválido"})
                    continue

                content = data.get("content", "").strip()
                if not content:
                    continue

                session_id = data.get("session_id")

                # Crear o reusar sesión
                if session_id and not current_session:
                    current_session = await SessionService.get_by_id(db, session_id)

                if not current_session:
                    current_session = await SessionService.create(
                        db,
                        SessionCreate(title=content[:80], project_id=project_id)
                    )
                    await websocket.send_json({
                        "type": "session_created",
                        "session_id": current_session.id,
                    })

                await websocket.send_json({"type": "thinking", "message": "El orquestador está procesando..."})

                try:
                    response = await run_orchestration(db, current_session, project, content)
                    await SessionService.update_status(db, current_session, SessionStatus.completed)
                    await websocket.send_json({
                        "type": "response",
                        "content": response,
                        "session_id": current_session.id,
                    })
                except Exception as e:
                    await SessionService.update_status(db, current_session, SessionStatus.error)
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Error en orquestación: {str(e)}",
                    })
                    current_session = None  # Próximo mensaje abrirá sesión nueva

        except WebSocketDisconnect:
            pass
