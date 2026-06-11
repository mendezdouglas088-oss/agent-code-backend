import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
class OpenRouterProvider:

    def __init__(self):

        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENAI_API_KEY")
        )

    def create_completion(
        self,
        model,
        messages,
        tools=None,
        stream=False
    ):

        return self.client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            stream=stream
        )