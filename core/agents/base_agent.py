from abc import ABC, abstractmethod

from core.memory.conversation_memory import ConversationMemory


class BaseAgent(ABC):

    def __init__(
        self,
        name,
        system_prompt,
        memory: ConversationMemory,
        provider
    ):
        self.name = name
        self.system_prompt = system_prompt
        self.memory = memory
        self.provider = provider

    @abstractmethod
    def run(self, prompt):
        pass