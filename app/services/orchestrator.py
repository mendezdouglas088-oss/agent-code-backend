"""
Motor del orquestador multi-agente.

Arquitectura:
  run_orchestration()
      └─ run_agent(orchestrator)           ← decide el plan y delega
              └─ tool: delegate_to_agent   ← invoca sub-agentes reales
                      └─ run_agent(backend_developer | qa | security | ...)
                              └─ tools: list_files, list_files_in_dir,
                                        read_file, edit_file, write_file,
                                        search_code, execute_command

Cada intervención queda registrada en AgentIntervention.
"""
import json
import os
import subprocess
import time
from openai import AsyncOpenAI, RateLimitError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.agent import Agent
from app.models.session import Session
from app.models.project import Project
from app.services.session_service import SessionService
from app.services.agent_service import AgentService


# ──────────────────────────────────────────────────────────────────────────────
# Herramientas reales (igual que agent.py original, adaptadas al proyecto)
# ──────────────────────────────────────────────────────────────────────────────

def _tool_list_files_in_dir(project: Project, directory: str = ".") -> dict:
    """Lista archivos en un directorio real del proyecto (como el original)."""
    target = os.path.join(project.path, directory) if directory != "." else project.path
    try:
        return {"files": os.listdir(target)}
    except Exception as e:
        return {"error": str(e)}


def _tool_list_files(project: Project) -> str:
    """Devuelve el árbol de archivos guardado en BD (vista rápida)."""
    return json.dumps(project.file_tree, ensure_ascii=False, indent=2)


def _tool_read_file(project: Project, path: str) -> str:
    """Lee el contenido real de un archivo del proyecto."""
    full_path = os.path.join(project.path, path)
    try:
        with open(full_path, encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error al leer el archivo {path}: {e}"


def _tool_edit_file(project: Project, path: str, new_text: str, prev_text: str = "") -> str:
    """
    Edita un archivo reemplazando prev_text por new_text.
    Si prev_text está vacío o el archivo no existe, lo crea con new_text.
    Idéntico al método edit_file del agent.py original.
    """
    full_path = os.path.join(project.path, path)
    existed = os.path.exists(full_path)
    try:
        if existed and prev_text:
            with open(full_path, encoding="utf-8") as f:
                content = f.read()
            if prev_text not in content:
                return f"Texto '{prev_text[:60]}...' no encontrado en el archivo"
            content = content.replace(prev_text, new_text)
        else:
            dir_name = os.path.dirname(full_path)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
            content = new_text

        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)

        action = "editado" if existed and prev_text else "creado"
        return f"Archivo {path} {action} exitosamente"
    except Exception as e:
        return f"Error al crear o editar el archivo {path}: {e}"


def _tool_write_file(project: Project, path: str, content: str, mode: str = "overwrite") -> str:
    """Escribe/sobreescribe/append en un archivo."""
    full_path = os.path.join(project.path, path)
    try:
        os.makedirs(os.path.dirname(full_path) or project.path, exist_ok=True)
        write_mode = "a" if mode == "append" else "w"
        with open(full_path, write_mode, encoding="utf-8") as f:
            f.write(content)
        return f"Archivo '{path}' guardado correctamente."
    except Exception as e:
        return f"Error al escribir '{path}': {e}"


def _tool_search_code(project: Project, pattern: str) -> str:
    """Busca un patrón en todos los archivos del proyecto."""
    results = []
    try:
        for dirpath, _, filenames in os.walk(project.path):
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                try:
                    with open(fpath, encoding="utf-8", errors="ignore") as f:
                        for i, line in enumerate(f, 1):
                            if pattern.lower() in line.lower():
                                rel = os.path.relpath(fpath, project.path)
                                results.append(f"{rel}:{i}: {line.rstrip()}")
                except Exception:
                    continue
    except Exception as e:
        return f"Error buscando '{pattern}': {e}"
    return "\n".join(results[:50]) if results else f"No se encontró '{pattern}'"


def _tool_execute_command(project: Project, command: str, cwd: str = "") -> str:
    """Ejecuta un comando en el directorio del proyecto."""
    work_dir = os.path.join(project.path, cwd) if cwd else project.path
    try:
        result = subprocess.run(
            command, shell=True, cwd=work_dir,
            capture_output=True, text=True, timeout=30,
            encoding="utf-8", errors="replace",
        )
        return json.dumps({
            "stdout": result.stdout[:3000],
            "stderr": result.stderr[:1000],
            "returncode": result.returncode,
        })
    except subprocess.TimeoutExpired:
        return json.dumps({"error": "Comando superó el límite de 30 segundos."})
    except Exception as e:
        return json.dumps({"error": str(e)})


def _execute_tool(tool_name: str, args: dict, project: Project) -> str:
    """Dispatcher central de herramientas."""
    if tool_name == "list_files_in_dir":
        return json.dumps(_tool_list_files_in_dir(project, args.get("directory", ".")))
    elif tool_name == "list_files":
        return _tool_list_files(project)
    elif tool_name == "read_file":
        return _tool_read_file(project, args.get("path", ""))
    elif tool_name == "edit_file":
        return _tool_edit_file(
            project,
            path=args.get("path", ""),
            new_text=args.get("new_text", ""),
            prev_text=args.get("prev_text", ""),
        )
    elif tool_name == "write_file":
        return _tool_write_file(
            project,
            path=args.get("path", ""),
            content=args.get("content", ""),
            mode=args.get("mode", "overwrite"),
        )
    elif tool_name == "search_code":
        return _tool_search_code(project, args.get("pattern", ""))
    elif tool_name == "execute_command":
        return _tool_execute_command(project, args.get("command", ""), args.get("cwd", ""))
    return f"Herramienta desconocida: {tool_name}"


# ──────────────────────────────────────────────────────────────────────────────
# Definición de herramientas por tipo de agente
# ──────────────────────────────────────────────────────────────────────────────

# Herramientas disponibles para sub-agentes
_TOOL_DEFINITIONS = {
    "list_files_in_dir": {
        "type": "function",
        "function": {
            "name": "list_files_in_dir",
            "description": "Lista los archivos que existen en un directorio del proyecto (por defecto la raíz)",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Subdirectorio relativo a listar. Por defecto '.' (raíz del proyecto)",
                    }
                },
                "required": [],
            },
        },
    },
    "list_files": {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "Muestra el árbol completo de archivos y directorios del proyecto",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    "read_file": {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Lee el contenido de un archivo del proyecto",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Ruta relativa del archivo"}
                },
                "required": ["path"],
            },
        },
    },
    "edit_file": {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": (
                "Edita un archivo reemplazando prev_text por new_text. "
                "Si prev_text está vacío o el archivo no existe, lo crea con new_text. "
                "Usa esto para modificaciones quirúrgicas sin sobreescribir todo el archivo."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Ruta relativa del archivo"},
                    "new_text": {"type": "string", "description": "Texto nuevo a insertar o reemplazo"},
                    "prev_text": {
                        "type": "string",
                        "description": "Texto exacto a reemplazar. Vacío = crear archivo nuevo con new_text",
                    },
                },
                "required": ["path", "new_text"],
            },
        },
    },
    "write_file": {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Escribe o sobreescribe completamente un archivo. Úsalo para archivos nuevos o reemplazos totales.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                    "mode": {
                        "type": "string",
                        "enum": ["overwrite", "append"],
                        "default": "overwrite",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    "search_code": {
        "type": "function",
        "function": {
            "name": "search_code",
            "description": "Busca un texto o patrón dentro de todos los archivos del proyecto",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Texto a buscar (case-insensitive)"}
                },
                "required": ["pattern"],
            },
        },
    },
    "execute_command": {
        "type": "function",
        "function": {
            "name": "execute_command",
            "description": "Ejecuta un comando de terminal en el directorio del proyecto",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Comando a ejecutar"},
                    "cwd": {"type": "string", "description": "Subdirectorio de trabajo (opcional)"},
                },
                "required": ["command"],
            },
        },
    },
}

# Herramienta especial que SOLO tiene el Orchestrator: delegar a sub-agentes
_DELEGATE_TOOL = {
    "type": "function",
    "function": {
        "name": "delegate_to_agent",
        "description": (
            "Delega una sub-tarea a un agente especializado. "
            "Usa esto para invocar al agente correcto según el tipo de trabajo. "
            "Roles disponibles: backend_developer, frontend_developer, architect, "
            "qa_engineer, security_reviewer, devops_engineer, database_specialist."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "description": "Rol del agente a invocar",
                    "enum": [
                        "backend_developer",
                        "frontend_developer",
                        "architect",
                        "qa_engineer",
                        "security_reviewer",
                        "devops_engineer",
                        "database_specialist",
                    ],
                },
                "task": {
                    "type": "string",
                    "description": "Descripción detallada y precisa de la tarea que debe realizar el agente",
                },
            },
            "required": ["role", "task"],
        },
    },
}


def _build_tools_for_agent(agent: Agent) -> list[dict]:
    """Construye la lista de herramientas permitidas para un agente."""
    tools = []
    for tool_name in agent.allowed_tools:
        if tool_name not in _TOOL_DEFINITIONS:
            continue
        # Validar permisos
        if tool_name in ("write_file", "edit_file"):
            if not agent.can_modify_files and not agent.can_create_files:
                continue
        if tool_name == "execute_command" and not agent.can_execute_commands:
            continue
        tools.append(_TOOL_DEFINITIONS[tool_name])
    return tools


# ──────────────────────────────────────────────────────────────────────────────
# Runner de agente genérico
# ──────────────────────────────────────────────────────────────────────────────

async def run_agent(
    client: AsyncOpenAI,
    agent: Agent,
    task: str,
    project: Project,
    extra_tools: list[dict] | None = None,
) -> tuple[str, list, int, dict]:
    """
    Ejecuta un agente hasta que devuelva una respuesta final o agote iteraciones.
    Retorna: (output_text, tool_calls_log, iterations_used, tokens_used)
    """
    messages = [
        {"role": "system", "content": agent.system_prompt},
        {"role": "user", "content": task},
    ]
    tools = _build_tools_for_agent(agent)
    if extra_tools:
        tools = extra_tools + tools

    tool_calls_log: list = []
    total_tokens = {"prompt": 0, "completion": 0}
    iterations = 0

    while iterations < agent.max_iterations:
        iterations += 1
        try:
            kwargs: dict = {"model": agent.model, "messages": messages}
            if tools:
                kwargs["tools"] = tools
            response = await client.chat.completions.create(**kwargs)
        except RateLimitError:
            await __import__("asyncio").sleep(10)
            continue
        except Exception as e:
            return (
                f"Error del agente {agent.name}: {e}",
                tool_calls_log, iterations, total_tokens,
            )

        if response.usage:
            total_tokens["prompt"] += response.usage.prompt_tokens or 0
            total_tokens["completion"] += response.usage.completion_tokens or 0

        msg = response.choices[0].message

        # Serializar el mensaje para el historial (evita problemas con objetos Pydantic)
        msg_dict: dict = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            msg_dict["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ]
        messages.append(msg_dict)

        # Sin tool calls → respuesta final
        if not msg.tool_calls:
            return msg.content or "", tool_calls_log, iterations, total_tokens

        # Procesar cada tool call
        for tc in msg.tool_calls:
            fn_name = tc.function.name
            try:
                args = json.loads(tc.function.arguments)
            except Exception:
                args = {}

            # delegate_to_agent es manejado por el caller (run_orchestration)
            # Si llega aquí es que el sub-agente lo está llamando (no debería),
            # devolvemos un placeholder para que el runner continúe.
            result = f"[delegate_to_agent no disponible para sub-agentes: usa tus herramientas directamente]"

            if fn_name != "delegate_to_agent":
                result = _execute_tool(fn_name, args, project)

            tool_calls_log.append({
                "tool": fn_name,
                "args": {k: str(v)[:200] for k, v in args.items()},
                "result": str(result)[:500],
            })

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": str(result),
            })

    return (
        f"[{agent.name}] Límite de iteraciones ({agent.max_iterations}) alcanzado.",
        tool_calls_log, iterations, total_tokens,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Orquestador principal con delegación real
# ──────────────────────────────────────────────────────────────────────────────

async def run_orchestration(
    db: AsyncSession,
    session: Session,
    project: Project,
    user_message: str,
) -> str:
    """
    Punto de entrada del motor multi-agente.

    Flujo:
      1. El Orchestrator recibe la tarea + contexto del proyecto.
      2. Cuando llama a delegate_to_agent(role, task):
         a. Se busca el agente con ese rol en BD.
         b. Se ejecuta run_agent() para ese sub-agente con su task.
         c. El resultado se inyecta como tool result al Orchestrator.
         d. Se registra la intervención del sub-agente en la sesión.
      3. El Orchestrator puede delegar a N agentes en secuencia.
      4. Al final consolida y devuelve su respuesta final.
    """
    client = AsyncOpenAI(
        base_url=settings.OPENAI_BASE_URL,
        api_key=settings.OPENAI_API_KEY,
    )

    orchestrator = await AgentService.get_orchestrator(db)
    if not orchestrator:
        return "Error: No se encontró el agente Orchestrator en el sistema."

    # Contexto inicial para el orquestador
    project_context = (
        f"Proyecto: {project.name}\n"
        f"Path: {project.path}\n"
        f"Estructura de archivos:\n"
        f"{json.dumps(project.file_tree, ensure_ascii=False, indent=2)}\n\n"
        f"Tarea del usuario: {user_message}"
    )

    # Historial de mensajes del orquestador (mantenemos estado entre iteraciones)
    orch_messages = [
        {"role": "system", "content": orchestrator.system_prompt},
        {"role": "user", "content": project_context},
    ]

    # El orquestador solo tiene: delegate_to_agent + read_file + list_files + search_code
    orch_tools = [_DELEGATE_TOOL] + [
        _TOOL_DEFINITIONS[t]
        for t in ["list_files", "list_files_in_dir", "read_file", "search_code"]
    ]

    orch_tool_calls_log: list = []
    orch_tokens = {"prompt": 0, "completion": 0}
    orch_iterations = 0

    final_output = ""

    while orch_iterations < orchestrator.max_iterations:
        orch_iterations += 1

        try:
            response = await client.chat.completions.create(
                model=orchestrator.model,
                messages=orch_messages,
                tools=orch_tools,
            )
        except RateLimitError:
            await __import__("asyncio").sleep(10)
            continue
        except Exception as e:
            final_output = f"Error del Orchestrator: {e}"
            break

        if response.usage:
            orch_tokens["prompt"] += response.usage.prompt_tokens or 0
            orch_tokens["completion"] += response.usage.completion_tokens or 0

        msg = response.choices[0].message

        # Serializar mensaje para el historial
        msg_dict: dict = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            msg_dict["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ]
        orch_messages.append(msg_dict)

        # Sin tool calls → respuesta final del orquestador
        if not msg.tool_calls:
            final_output = msg.content or ""
            break

        # Procesar tool calls del orquestador
        for tc in msg.tool_calls:
            fn_name = tc.function.name
            try:
                args = json.loads(tc.function.arguments)
            except Exception:
                args = {}

            if fn_name == "delegate_to_agent":
                # ── DELEGACIÓN A SUB-AGENTE ──────────────────────────────────
                role = args.get("role", "")
                task = args.get("task", "")

                sub_agent = await AgentService.get_by_role(db, role)
                if not sub_agent:
                    tool_result = f"No se encontró agente con rol '{role}'. Roles disponibles: backend_developer, qa_engineer, security_reviewer, architect, devops_engineer, database_specialist."
                else:
                    # Añadir contexto del proyecto a la tarea del sub-agente
                    enriched_task = (
                        f"Proyecto: {project.name} | Path: {project.path}\n\n"
                        f"{task}"
                    )

                    sub_output, sub_tc_log, sub_iters, sub_tokens = await run_agent(
                        client, sub_agent, enriched_task, project
                    )

                    # Registrar la intervención del sub-agente en la sesión
                    await SessionService.add_intervention(
                        db,
                        session_id=session.id,
                        agent_id=sub_agent.id,
                        input_message=task,
                        output_message=sub_output,
                        tool_calls=sub_tc_log,
                        iterations_used=sub_iters,
                        tokens_used=sub_tokens,
                    )

                    tool_result = (
                        f"[{sub_agent.name}] completó la tarea.\n\n"
                        f"Resultado:\n{sub_output}"
                    )

                orch_tool_calls_log.append({
                    "tool": "delegate_to_agent",
                    "args": {"role": role, "task": task[:200]},
                    "result": tool_result[:500],
                })

            else:
                # Herramientas directas del orquestador (read_file, search_code, etc.)
                tool_result = _execute_tool(fn_name, args, project)
                orch_tool_calls_log.append({
                    "tool": fn_name,
                    "args": {k: str(v)[:200] for k, v in args.items()},
                    "result": str(tool_result)[:500],
                })

            orch_messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": str(tool_result),
            })

    else:
        final_output = "[Orchestrator] Límite de iteraciones alcanzado sin respuesta final."

    # Registrar la intervención del orquestador
    await SessionService.add_intervention(
        db,
        session_id=session.id,
        agent_id=orchestrator.id,
        input_message=user_message,
        output_message=final_output,
        tool_calls=orch_tool_calls_log,
        iterations_used=orch_iterations,
        tokens_used=orch_tokens,
    )

    return final_output
