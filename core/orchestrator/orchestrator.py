from core.orchestrator.registry import AgentRegistry
from core.orchestrator.router import Router


class Orchestrator:

    def __init__(
        self,
        registry: AgentRegistry,
        router: Router
    ):

        self.registry = registry
        self.router = router

    def execute(self, prompt):

        agent_name = self.router.route(
            prompt
        )

        agent = self.registry.get(
            agent_name
        )

        return agent.run(prompt)