from dotenv import load_dotenv

from core.memory.conversation_memory import ConversationMemory
from core.providers.openrouter_provider import OpenRouterProvider

from core.agents.coding_agent import CodingAgent

from core.orchestrator.registry import AgentRegistry
from core.orchestrator.router import Router
from core.orchestrator.orchestrator import Orchestrator

load_dotenv()

memory = ConversationMemory()

provider = OpenRouterProvider()

coding_agent = CodingAgent(
    memory=memory,
    provider=provider
)

registry = AgentRegistry()

registry.register(
    coding_agent
)

orchestrator = Orchestrator(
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