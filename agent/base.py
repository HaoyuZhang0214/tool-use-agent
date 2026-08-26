from agent.llm_client import LLMClient
from conf.config import Settings


class BaseAgent:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = LLMClient(settings)

    async def invoke(self, request: str) -> str:
        response = await self.client.ainvoke(
            system_prompt="You are a helpful assistant.",
            user_prompt=request,
        )
        return self.client.extract_content(response)
