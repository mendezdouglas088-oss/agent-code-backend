# Agent Backend API v2.0

Backend multi-agente con FastAPI, PostgreSQL y Redis. Permite gestionar usuarios, proyectos con escaneo de directorios, sesiones de conversación y agentes IA configurables.

---

## Estructura del proyecto

```
agent-backend/
├── app/
│   ├── main.py                    # Entry point FastAPI
│   ├── core/
│   │   ├── config.py              # Settings (pydantic-settings)
│   │   └── security.py            # JWT, hashing, get_current_user
│   ├── database/
│   │   ├── postgres.py            # AsyncEngine, Base, get_db
│   │   └── redis.py               # Redis client
│   ├── models/
│   │   ├── user.py                # User ORM
│   │   ├── project.py             # Project ORM (file_tree JSON)
│   │   ├── agent.py               # Agent ORM (configuración completa)
│   │   └── session.py             # Session + AgentIntervention ORM
│   ├── schemas/
│   │   ├── user.py                # Pydantic schemas usuario
│   │   ├── project.py             # Pydantic schemas proyecto
│   │   ├── agent.py               # Pydantic schemas agente
│   │   └── session.py             # Pydantic schemas sesión
│   ├── services/
│   │   ├── user_service.py        # CRUD usuarios
│   │   ├── project_service.py     # CRUD proyectos + scan_directory
│   │   ├── agent_service.py       # CRUD agentes + seed agentes sistema
│   │   ├── session_service.py     # CRUD sesiones + intervenciones
│   │   └── orchestrator.py        # Motor multi-agente
│   ├── api/
│   │   ├── auth.py                # POST /register, /login, GET /me
│   │   ├── users.py               # GET/PUT/DELETE /users/me
│   │   ├── projects.py            # CRUD proyectos
│   │   ├── agents.py              # CRUD agentes
│   │   └── sessions.py            # CRUD sesiones + POST /chat
│   └── websocket/
│       └── chat.py                # WS /ws/chat/{project_id}
├── migrations/                    # Alembic
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## Puesta en marcha

### 1. Configuración

```bash
cp .env.example .env
# Editar .env con tu OPENAI_API_KEY y SECRET_KEY
```

### 2. Docker (recomendado)

```bash
docker compose up --build
```

La API estará disponible en `http://localhost:8000`.  
Documentación interactiva: `http://localhost:8000/docs`

### 3. Local (sin Docker)

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Asegúrate de tener PostgreSQL y Redis corriendo
# Ajusta DATABASE_URL y REDIS_URL en .env

uvicorn app.main:app --reload
```

---

## API Reference

### Auth

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/auth/register` | Registro de usuario |
| POST | `/api/auth/login` | Login (form-data: username/password) |
| GET | `/api/auth/me` | Perfil del usuario autenticado |

### Usuarios

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/users/me` | Obtener perfil |
| PUT | `/api/users/me` | Actualizar perfil |
| DELETE | `/api/users/me` | Eliminar cuenta |

### Proyectos

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/projects/` | Crear proyecto (pasa `path` del directorio) |
| GET | `/api/projects/` | Listar proyectos del usuario |
| GET | `/api/projects/{id}` | Obtener proyecto con file_tree |
| PUT | `/api/projects/{id}` | Editar nombre del proyecto |
| POST | `/api/projects/{id}/refresh` | Re-escanear directorio |
| DELETE | `/api/projects/{id}` | Eliminar proyecto |

**Crear proyecto:**
```json
POST /api/projects/
{
  "path": "/home/user/mi-proyecto"
}
```
El nombre se extrae automáticamente del basename del directorio.  
Se escanean y guardan todos los archivos y subdirectorios (2 niveles).

### Agentes

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/agents/` | Listar todos los agentes (sistema + personalizados) |
| GET | `/api/agents/{id}` | Obtener agente |
| POST | `/api/agents/` | Crear agente personalizado |
| PUT | `/api/agents/{id}` | Editar agente (no aplica a agentes sistema) |
| DELETE | `/api/agents/{id}` | Eliminar agente personalizado |

### Agentes del sistema (no modificables)

- **Orchestrator** — Orquestador principal, decide qué agentes invocar
- **Backend Developer** — FastAPI, NestJS, Django, bases de datos
- **QA Engineer** — Pruebas y revisión de código (solo lectura)
- **Security Reviewer** — Auditoría de seguridad (solo lectura)
- **Architect** — Diseño de arquitectura y documentación

### Sesiones y Chat

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/sessions/` | Crear sesión para un proyecto |
| GET | `/api/sessions/project/{project_id}` | Listar sesiones del proyecto |
| GET | `/api/sessions/{id}` | Sesión con todas las intervenciones de agentes |
| POST | `/api/sessions/chat` | Chat REST (crea sesión automáticamente) |
| DELETE | `/api/sessions/{id}` | Eliminar sesión |

**Chat REST:**
```json
POST /api/sessions/chat
{
  "content": "Añade autenticación JWT al proyecto",
  "project_id": 1,
  "session_id": null
}
```

**Chat WebSocket:**
```
ws://localhost:8000/ws/chat/{project_id}?token=<JWT>
```

Mensajes enviados:
```json
{"content": "Añade validación al endpoint de users", "session_id": null}
```

Mensajes recibidos:
```json
{"type": "thinking", "message": "El orquestador está procesando..."}
{"type": "response", "content": "...", "session_id": 1}
{"type": "session_created", "session_id": 1}
```

---

## Modelos de agentes

Puedes crear agentes personalizados con capacidades específicas:

```json
{
  "name": "Mi Senior Backend",
  "role": "backend_developer",
  "system_prompt": "Siempre usa Clean Architecture...",
  "capabilities": ["nestjs", "postgres", "clean-architecture"],
  "allowed_tools": ["read_file", "write_file", "execute_command"],
  "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
  "temperature": 0.2,
  "can_create_files": true,
  "can_modify_files": true,
  "can_delete_files": false,
  "can_execute_commands": true,
  "max_iterations": 5
}
```

---

## Migraciones con Alembic

```bash
# Crear migración
alembic revision --autogenerate -m "initial"

# Aplicar migraciones
alembic upgrade head

# Revertir
alembic downgrade -1
```

> Las tablas también se crean automáticamente al arrancar (via `create_tables()` en lifespan).
