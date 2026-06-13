from dotenv import load_dotenv

from core.memory.conversation_memory import ConversationMemory
from core.providers.openrouter_provider import OpenRouterProvider

from core.agents.coding_agent import CodingAgent

from core.orchestrator.registry import AgentRegistry
from core.orchestrator.router import Router
from core.orchestrator.orchestrator import Orchestrator

load_dotenv()

memory = ConversationMemory() # memoria para almacenar el historial de la conversación

provider = OpenRouterProvider() # conexion a la API de OpenRouter

coding_agent = CodingAgent( # agente de codificación que utiliza la memoria y el proveedor para generar respuestas
    memory=memory,
    provider=provider
)

registry = AgentRegistry() # registro de agentes disponibles, en este caso solo el agente de codificación, pero se pueden agregar más agentes para diferentes tareas

registry.register( # registramos el agente de codificación en el registro de agentes
    coding_agent
)

orchestrator = Orchestrator( # orquestador que se encargará de recibir los prompts del usuario, determinar qué agente es el más adecuado para responder y ejecutar
    registry=registry,
    router=Router()
)

print("Asistente: Hola! Soy tu asistente de codificación. ¿En qué puedo ayudarte hoy?")

while True:

    prompt = input("Tú: ").strip()

    if not prompt:
        continue

    if prompt.lower() in (
        "salir",
        "exit",
        "bye"
    ):
        break

    orchestrator.execute(
        prompt
    )