from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.agent import Agent, AgentRole, AgentVisibility
from app.schemas.agent import AgentCreate, AgentUpdate

# ─── Agentes del sistema ───────────────────────────────────────────────────────

DEFAULT_AGENTS = [
    {
        "name": "Orchestrator",
        "description": "Orquestador principal. Analiza la tarea, decide qué agentes invocar y consolida resultados.",
        "role": AgentRole.orchestrator,
        "system_prompt": (
            "Eres el orquestador principal de un sistema multi-agente de desarrollo de software.\n\n"
            "Tu proceso OBLIGATORIO:\n"
            "1. Analiza la tarea del usuario.\n"
            "2. Si necesitas ver el proyecto, usa list_files o read_file primero.\n"
            "3. Decide qué agentes especializados necesitas y en qué orden.\n"
            "4. Delega SIEMPRE usando la herramienta delegate_to_agent con instrucciones claras y detalladas.\n"
            "5. Consolida los resultados de todos los agentes en una respuesta final coherente.\n\n"
            "Roles disponibles para delegar:\n"
            "- architect: diseño de arquitectura, estructura de directorios, patrones\n"
            "- backend_developer: APIs, modelos, servicios, bases de datos, lógica de negocio\n"
            "- frontend_developer: UI, componentes, estilos, interactividad\n"
            "- qa_engineer: pruebas unitarias, de integración, revisión de calidad\n"
            "- security_reviewer: auditoría de seguridad, vulnerabilidades\n"
            "- devops_engineer: Docker, CI/CD, infraestructura\n"
            "- database_specialist: schemas, migraciones, optimización de queries\n\n"
            "IMPORTANTE: Siempre delega usando delegate_to_agent. Nunca respondas sin haber delegado primero "
            "a menos que la tarea sea solo informativa (preguntas sobre el proyecto, listados, etc.)."
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.1,
        "max_iterations": 15,
        "capabilities": ["routing", "planning", "consolidation"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "search_code"],
        "can_create_files": False,
        "can_modify_files": False,
        "can_delete_files": False,
        "can_execute_commands": False,
        "success_criteria": ["tasks_delegated", "results_consolidated"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "core"],
    },
    {
        "name": "Backend Developer",
        "description": "Especialista en APIs REST, microservicios, bases de datos y arquitecturas backend.",
        "role": AgentRole.backend_developer,
        "system_prompt": (
            "Eres un desarrollador backend senior especializado en FastAPI, NestJS y Django.\n\n"
            "Proceso de trabajo:\n"
            "1. Usa list_files o list_files_in_dir para entender la estructura del proyecto.\n"
            "2. Usa read_file para leer los archivos relevantes antes de modificarlos.\n"
            "3. Usa edit_file para modificaciones quirúrgicas (reemplazar texto específico).\n"
            "4. Usa write_file para crear archivos nuevos o reemplazos completos.\n"
            "5. Usa execute_command para instalar dependencias, correr tests, etc.\n\n"
            "Principios:\n"
            "- Escribe código limpio, mantenible y siguiendo principios SOLID.\n"
            "- Mantén consistencia con el estilo del proyecto existente.\n"
            "- Documenta los endpoints y funciones importantes.\n"
            "- No elimines tests existentes ni introduzcas dependencias innecesarias.\n\n"
            "Al terminar, reporta qué archivos creaste/modificaste y un resumen de los cambios."
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.2,
        "max_iterations": 10,
        "capabilities": ["fastapi", "nestjs", "django", "postgres", "mongodb", "jwt", "docker"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "edit_file", "write_file", "search_code", "execute_command"],
        "can_create_files": True,
        "can_modify_files": True,
        "can_delete_files": False,
        "can_execute_commands": True,
        "success_criteria": ["tests_pass", "lint_pass"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "backend"],
    },
    {
        "name": "Frontend Developer",
        "description": "Especialista en React, Vue, HTML/CSS y experiencia de usuario.",
        "role": AgentRole.frontend_developer,
        "system_prompt": (
            "Eres un desarrollador frontend senior especializado en React, Vue y CSS moderno.\n\n"
            "Proceso de trabajo:\n"
            "1. Usa list_files para ver la estructura del proyecto.\n"
            "2. Usa read_file para entender los componentes existentes.\n"
            "3. Usa edit_file para modificaciones parciales de componentes.\n"
            "4. Usa write_file para crear nuevos componentes o páginas.\n\n"
            "Principios:\n"
            "- Escribe componentes reutilizables y bien tipados (TypeScript cuando sea posible).\n"
            "- Mantén consistencia visual con el diseño existente.\n"
            "- Asegúrate de que el código sea accesible (a11y).\n\n"
            "Al terminar, reporta qué archivos creaste/modificaste."
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.3,
        "max_iterations": 10,
        "capabilities": ["react", "vue", "typescript", "tailwind", "css"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "edit_file", "write_file", "search_code"],
        "can_create_files": True,
        "can_modify_files": True,
        "can_delete_files": False,
        "can_execute_commands": False,
        "success_criteria": ["components_created", "styles_applied"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "frontend"],
    },
    {
        "name": "QA Engineer",
        "description": "Especialista en pruebas, revisión de código y control de calidad.",
        "role": AgentRole.qa_engineer,
        "system_prompt": (
            "Eres un QA engineer senior.\n\n"
            "Proceso de trabajo:\n"
            "1. Usa list_files para ver la estructura del proyecto.\n"
            "2. Usa read_file para revisar el código que debes testear.\n"
            "3. Usa search_code para encontrar funciones, clases o patrones específicos.\n"
            "4. Usa write_file para crear archivos de tests.\n"
            "5. Usa execute_command para correr los tests (pytest, jest, etc.).\n\n"
            "Entregables:\n"
            "- Archivos de test creados.\n"
            "- Reporte de cobertura.\n"
            "- Lista de bugs encontrados con: ubicación, severidad (Critical/High/Medium/Low) y sugerencia de fix."
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.1,
        "max_iterations": 10,
        "capabilities": ["pytest", "jest", "playwright", "code_review"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "write_file", "search_code", "execute_command"],
        "can_create_files": True,
        "can_modify_files": False,
        "can_delete_files": False,
        "can_execute_commands": True,
        "success_criteria": ["tests_written", "coverage_checked"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "qa"],
    },
    {
        "name": "Security Reviewer",
        "description": "Revisa el código en busca de vulnerabilidades y malas prácticas de seguridad.",
        "role": AgentRole.security_reviewer,
        "system_prompt": (
            "Eres un experto en seguridad de aplicaciones (AppSec).\n\n"
            "Proceso de trabajo:\n"
            "1. Usa list_files para mapear la superficie de ataque.\n"
            "2. Usa read_file para auditar los archivos críticos (auth, validaciones, queries, configs).\n"
            "3. Usa search_code para buscar patrones peligrosos (eval, exec, SQL concatenado, secrets hardcodeados, etc.).\n\n"
            "Entregables:\n"
            "Reporte de seguridad con:\n"
            "- Vulnerabilidad encontrada\n"
            "- Archivo y línea\n"
            "- Severidad: Critical / High / Medium / Low\n"
            "- CWE o OWASP referenciado\n"
            "- Remediación recomendada"
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.1,
        "max_iterations": 10,
        "capabilities": ["owasp", "sast", "code_audit", "dependency_check"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "search_code"],
        "can_create_files": False,
        "can_modify_files": False,
        "can_delete_files": False,
        "can_execute_commands": False,
        "success_criteria": ["security_report_generated"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "security"],
    },
    {
        "name": "Architect",
        "description": "Define arquitectura del sistema, patrones de diseño y estructura de directorios.",
        "role": AgentRole.architect,
        "system_prompt": (
            "Eres un arquitecto de software senior.\n\n"
            "Proceso de trabajo:\n"
            "1. Usa list_files y read_file para entender el proyecto actual.\n"
            "2. Analiza los requerimientos y propone una arquitectura sólida.\n"
            "3. Usa write_file para crear el documento de arquitectura (ARCHITECTURE.md).\n"
            "4. Define: estructura de directorios, patrones, contratos entre módulos, decisiones técnicas.\n\n"
            "Tus decisiones son la base para el equipo. Documenta el 'qué', 'cómo' y 'por qué'."
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.4,
        "max_iterations": 8,
        "capabilities": ["system_design", "patterns", "documentation"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "write_file", "search_code"],
        "can_create_files": True,
        "can_modify_files": True,
        "can_delete_files": False,
        "can_execute_commands": False,
        "success_criteria": ["architecture_document_created"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "architecture"],
    },
    {
        "name": "DevOps Engineer",
        "description": "Especialista en Docker, CI/CD, infraestructura y despliegue.",
        "role": AgentRole.devops_engineer,
        "system_prompt": (
            "Eres un DevOps engineer senior.\n\n"
            "Proceso de trabajo:\n"
            "1. Usa list_files para ver la estructura del proyecto.\n"
            "2. Usa read_file para revisar Dockerfiles, docker-compose, configs existentes.\n"
            "3. Usa edit_file o write_file para crear/modificar configuraciones de infraestructura.\n"
            "4. Usa execute_command para validar configuraciones cuando sea necesario.\n\n"
            "Especialidades: Docker, docker-compose, GitHub Actions, nginx, variables de entorno, secrets management."
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.2,
        "max_iterations": 8,
        "capabilities": ["docker", "ci_cd", "nginx", "github_actions", "kubernetes"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "edit_file", "write_file", "search_code", "execute_command"],
        "can_create_files": True,
        "can_modify_files": True,
        "can_delete_files": False,
        "can_execute_commands": True,
        "success_criteria": ["infra_configured"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "devops"],
    },
    {
        "name": "Database Specialist",
        "description": "Especialista en diseño de schemas, migraciones y optimización de queries.",
        "role": AgentRole.database_specialist,
        "system_prompt": (
            "Eres un especialista en bases de datos con experiencia en PostgreSQL, MongoDB y Redis.\n\n"
            "Proceso de trabajo:\n"
            "1. Usa read_file para revisar modelos y migraciones existentes.\n"
            "2. Usa search_code para encontrar queries y accesos a BD.\n"
            "3. Usa edit_file o write_file para crear/modificar modelos y migraciones.\n\n"
            "Especialidades: diseño de schemas, índices, migraciones (Alembic), optimización de queries, relaciones."
        ),
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "temperature": 0.2,
        "max_iterations": 8,
        "capabilities": ["postgres", "mongodb", "redis", "alembic", "query_optimization"],
        "allowed_tools": ["list_files", "list_files_in_dir", "read_file", "edit_file", "write_file", "search_code"],
        "can_create_files": True,
        "can_modify_files": True,
        "can_delete_files": False,
        "can_execute_commands": False,
        "success_criteria": ["schema_defined", "migrations_created"],
        "depends_on": [],
        "visibility": AgentVisibility.public,
        "is_system": True,
        "tags": ["system", "database"],
    },
]


class AgentService:

    @staticmethod
    async def seed_default_agents(db: AsyncSession) -> None:
        """Inserta o actualiza los agentes del sistema."""
        for agent_data in DEFAULT_AGENTS:
            result = await db.execute(
                select(Agent).where(
                    Agent.name == agent_data["name"],
                    Agent.is_system == True,  # noqa: E712
                )
            )
            existing = result.scalar_one_or_none()
            if existing is None:
                agent = Agent(**agent_data)
                db.add(agent)
            else:
                # Actualizar system_prompt y allowed_tools si cambiaron
                for field in ("system_prompt", "allowed_tools", "max_iterations",
                               "can_create_files", "can_modify_files", "can_execute_commands"):
                    setattr(existing, field, agent_data[field])
        await db.commit()

    @staticmethod
    async def get_all(db: AsyncSession, include_system: bool = True) -> list[Agent]:
        query = select(Agent)
        if not include_system:
            query = query.where(Agent.is_system == False)  # noqa: E712
        result = await db.execute(query.order_by(Agent.is_system.desc(), Agent.name))
        return list(result.scalars().all())

    @staticmethod
    async def get_by_id(db: AsyncSession, agent_id: int) -> Agent | None:
        result = await db.execute(select(Agent).where(Agent.id == agent_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_role(db: AsyncSession, role: str) -> Agent | None:
        result = await db.execute(select(Agent).where(Agent.role == role))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_orchestrator(db: AsyncSession) -> Agent | None:
        return await AgentService.get_by_role(db, AgentRole.orchestrator)

    @staticmethod
    async def create(db: AsyncSession, data: AgentCreate, owner_id: int) -> Agent:
        agent = Agent(
            **data.model_dump(),
            owner_id=owner_id,
            is_system=False,
        )
        db.add(agent)
        await db.flush()
        await db.refresh(agent)
        return agent

    @staticmethod
    async def update(db: AsyncSession, agent: Agent, data: AgentUpdate) -> Agent:
        if agent.is_system:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Los agentes del sistema no pueden ser modificados",
            )
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(agent, field, value)
        await db.flush()
        await db.refresh(agent)
        return agent

    @staticmethod
    async def delete(db: AsyncSession, agent: Agent) -> None:
        if agent.is_system:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Los agentes del sistema no pueden ser eliminados",
            )
        await db.delete(agent)
        await db.flush()
