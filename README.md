# Agent Source — Sistema Multiagente

Este repositorio implementa un **sistema multiagente** en Python capaz de interactuar con el sistema de archivos y la terminal para realizar tareas reales de desarrollo de software. Basado conceptualmente en el video "Tu primer agente de IA" del canal **Ringa Tech** y en la publicación de Thorsten Ball en [Ampcode.com](https://ampcode.com/how-to-build-an-agent).

---

## 🏗️ Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────────┐
│                           main.py                                │
│                    (Punto de entrada / REPL)                     │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Orchestrator                              │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────┐  │
│  │   Router    │───▶│  Registry   │───▶│   Agent (BaseAgent)  │  │
│  └─────────────┘    └─────────────┘    └──────────┬──────────┘  │
└───────────────────────────────────────────────────┼──────────────┘
                                                    │
                                    ┌───────────────┴───────────────┐
                                    ▼                               ▼
                          ┌─────────────────┐               ┌─────────────────┐
                          │  Memory         │               │  Provider       │
                          │  (Conversation) │               │  (OpenRouter)   │
                          └─────────────────┘               └─────────────────┘
                                    │
                                    ▼
                          ┌─────────────────┐
                          │  Tools          │
                          │  ┌───────────┐  │
                          │  │FileTools  │  │
                          │  │Terminal   │  │
                          │  │Tools      │  │
                          │  └───────────┘  │
                          └─────────────────┘
```

### Componentes Principales

| Componente | Archivo | Responsabilidad |
|------------|---------|-----------------|
| **Orchestrator** | `core/orchestrator/orchestrator.py` | Coordena el flujo: enruta → obtiene agente → ejecuta |
| **Router** | `core/orchestrator/router.py` | Decide qué agente usar según el prompt (palabras clave) |
| **Registry** | `core/orchestrator/registry.py` | Registro y lookup de agentes por nombre |
| **BaseAgent** | `core/agents/base_agent.py` | Clase abstracta base con memoria, proveedor y system prompt |
| **CodingAgent** | `core/agents/coding_agent.py` | Agente experto en desarrollo con herramientas de archivo/terminal |
| **Memory** | `core/memory/conversation_memory.py` | Historial de conversación (user, assistant, tool) |
| **Provider** | `core/providers/openrouter_provider.py` | Cliente OpenAI-compatible apuntando a OpenRouter |
| **Tools** | `core/tools/*.py` | Herramientas: listar, leer, editar archivos y ejecutar comandos |

---

## 🤖 ¿Qué hace el agente?

El **CodingAgent** es un asistente conversacional en español que, además de responder preguntas, puede:

| Herramienta | Descripción |
|-------------|-------------|
| `list_files_in_dir` | Lista archivos y carpetas de un directorio (exploración) |
| `read_file` | Lee el contenido completo de un archivo (requerido antes de editar) |
| `edit_file` | Crea o edita archivos (sobrescribe o reemplaza fragmento con `prev_text`) |
| `execute_command` | Ejecuta comandos en la terminal y devuelve stdout/stderr/código |

### Comportamiento del Loop de Agente

1. **Memoria persistente**: El agente mantiene el historial completo de la conversación en cada llamada al modelo
2. **Iteraciones con herramientas**: Si el modelo decide usar una herramienta, la ejecuta y vuelve a llamar al modelo con el resultado — repitiendo hasta obtener respuesta final
3. **Manejo de rate limits**: Si se alcanza el límite de la API (OpenRouter), espera 60 segundos automáticamente y reintenta
4. **Recuperación de truncamiento JSON**: Detecta argumentos truncados en tool calls y guía al modelo para reintentos progresivos (fragmentos más pequeños)
5. **Salida**: Escribe `salir`, `exit`, `bye` o `sayonara` para terminar

---

## ⚙️ Configuración

### Requisitos
- Python 3.10+
- Cuenta en [OpenRouter](https://openrouter.ai) con API key

### Instalación

```bash
# 1. Clonar el repositorio
git clone <url-del-repo>
cd <directorio-del-proyecto>

# 2. (Opcional) Crear y activar entorno virtual
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# 3. Instalar dependencias
pip install -r requirements.txt
```

### Variables de entorno (`.env`)

Crea un archivo `.env` en la raíz:

```env
OPENAI_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxx
```

> **Importante**: La clave debe ser de **OpenRouter** (formato `sk-or-v1-...`), no de OpenAI directamente. El proyecto usa el endpoint `https://openrouter.ai/api/v1`.

### Modelo por defecto

El `CodingAgent` usa: `nvidia/nemotron-3-ultra-550b-a55b:free` (modelo gratuito en OpenRouter). Puedes cambiarlo en `core/agents/coding_agent.py` → atributo `self.model`.

---

## 🚀 Ejecución

```bash
# Activar entorno virtual (si lo creaste)
source .venv/bin/activate

# Ejecutar
python main.py
```

Verás:
```
Mi primer sistema multiagente
Tú: 
```

Escribe tu solicitud en lenguaje natural. Ejemplos:

```
Tú: Lista los archivos del proyecto
Tú: Lee el archivo core/agents/coding_agent.py
Tú: Crea un archivo hola.py que imprima "Hola mundo"
Tú: Ejecuta el archivo hola.py
Tú: Refactoriza la función edit_file para que valide encoding
```

---

## 📁 Estructura del Proyecto

```
.
├── .env                    # Variables de entorno (API key)
├── .gitignore
├── main.py                 # Punto de entrada (REPL)
├── requirements.txt        # Dependencias Python
├── README.md               # Documentación original
├── README_2.md             # Esta documentación extendida
├── core/
│   ├── agent.py            # Agente legacy (monolítico, referencia)
│   ├── agents/
│   │   ├── base_agent.py   # Clase base abstracta
│   │   └── coding_agent.py # Agente principal con herramientas
│   ├── memory/
│   │   └── conversation_memory.py  # Historial de conversación
│   ├── orchestrator/
│   │   ├── orchestrator.py # Coordinador principal
│   │   ├── registry.py     # Registro de agentes
│   │   └── router.py       # Enrutador por palabras clave
│   ├── providers/
│   │   └── openrouter_provider.py  # Cliente OpenRouter
│   └── tools/
│       ├── file_tools.py       # Operaciones de archivo
│       ├── terminal_tools.py   # Ejecución de comandos
│       ├── tool_definitions.py # JSON Schema de herramientas
│       └── registry_tools.py   # Registro unificado de herramientas
```

---

## 🔧 Detalles Técnicos

### Flujo de una Petición

```
Usuario escribe prompt
        │
        ▼
Orchestrator.execute(prompt)
        │
        ├─▶ Router.route(prompt)  ──▶ "coding-agent" (por defecto)
        │
        ├─▶ Registry.get("coding-agent")  ──▶ Instancia CodingAgent
        │
        └─▶ CodingAgent.run(prompt)
                │
                ├─▶ Memory.add("user", prompt)
                │
                ├─▶ Loop (máx 25 iteraciones):
                │     ├─▶ Construye messages: [system] + memory
                │     ├─▶ Provider.create_completion(model, messages, tools)
                │     ├─▶ Process_response(response)
                │     │     ├─▶ Si hay tool_calls → ejecuta herramientas
                │     │     │     ├─▶ FileTools / TerminalTools
                │     │     │     └─▶ Memory.add("tool", result, tool_call_id)
                │     │     └─▶ Si NO hay tool_calls → Memory.add("assistant", content) → BREAK
                │     └─▶ Manejo RateLimitError (espera 60s y reintenta)
                │
                └─▶ Retorna último mensaje del asistente
```

### Manejo de Truncamiento JSON (Output Tokens)

Cuando el modelo genera tool calls con argumentos muy largos (ej. `edit_file` con `new_text` completo), la respuesta puede truncarse. El `CodingAgent` implementa **recuperación escalonada**:

| Intento | Estrategia |
|---------|------------|
| 1ª vez | Reintentar; sugerir usar `prev_text` + `new_text` corto |
| 2ª vez | Forzar `prev_text` con fragmento mínimo posible |
| 3ª+ vez | Rendirse; informar al usuario y sugerir reiniciar con instrucción acotada |

Esto evita bucles infinitos de errores 400 por JSON inválido.

### Diferencias con `core/agent.py` (Legacy)

El archivo `core/agent.py` contiene la **versión original monolítica** (single-agent, streaming manual, sin orchestrator). Se mantiene como referencia histórica. La arquitectura actual (`core/agents/`, `core/orchestrator/`) es modular, extensible y preparada para múltiples agentes especializados.

---

## 🛣️ Roadmap / Próximos Pasos

- [ ] **Más agentes especializados**: `BackendAgent` (NestJS), `FrontendAgent` (React), `DevOpsAgent` (Docker/K8s)
- [ ] **Router inteligente**: Usar embedding/LLM en lugar de palabras clave
- [ ] **Streaming real**: Implementar `stream=True` en `CodingAgent.run()`
- [ ] **Persistencia de memoria**: Guardar/cargar conversaciones en disco (SQLite/JSON)
- [ ] **Tests unitarios**: Cobertura para tools, memory, orchestrator
- [ ] **CLI con argumentos**: `python main.py "tarea"` modo no interactivo
- [ ] **Dockerfile**: Contenedor listo para producción

---

## 📦 Dependencias Principales (`requirements.txt`)

```txt
openai>=1.0.0      # Cliente OpenAI (compatible OpenRouter)
python-dotenv      # Carga de .env
```

---

## 🙏 Agradecimientos

- **Thorsten Ball** — [How to Build an Agent](https://ampcode.com/how-to-build-an-agent) (inspiración arquitectural)
- **Ringa Tech** — Video "Tu primer agente de IA" (base conceptual)
- **OpenRouter** — Proveedor unificado de modelos LLM

---
