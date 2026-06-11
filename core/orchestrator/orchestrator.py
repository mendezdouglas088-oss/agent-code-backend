class Orchestrator:

    def __init__(
        self,
        registry,
        router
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