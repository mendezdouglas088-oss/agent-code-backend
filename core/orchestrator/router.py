class Router:

    def route(self, prompt):

        prompt = prompt.lower()

        if "nestjs" in prompt:
            return "backend-agent"

        if "react" in prompt:
            return "frontend-agent"

        return "coding-agent"