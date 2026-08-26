import json
from typing import Any, AsyncIterator

from openai import AsyncOpenAI, OpenAI

from conf.config import Settings


class LLMClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model = settings.model
        self._client: OpenAI | None = None
        self._async_client: AsyncOpenAI | None = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(
                base_url=self.settings.base_url or None,
                api_key=self.settings.api_key or "not-configured",
            )
        return self._client

    @property
    def async_client(self) -> AsyncOpenAI:
        if self._async_client is None:
            self._async_client = AsyncOpenAI(
                base_url=self.settings.base_url or None,
                api_key=self.settings.api_key or "not-configured",
            )
        return self._async_client

    def _build_messages(
        self,
        system_prompt: str,
        user_prompt: str | None = None,
        context: list[dict] | None = None,
    ) -> list[dict]:
        messages: list[dict] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if context:
            messages.extend(context)
        if user_prompt:
            messages.append({"role": "user", "content": user_prompt})
        return messages

    def invoke(
        self,
        system_prompt: str,
        user_prompt: str | None = None,
        context: list[dict] | None = None,
        tools: list[dict] | None = None,
    ) -> Any:
        messages = self._build_messages(system_prompt, user_prompt, context)
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        return self.client.chat.completions.create(**kwargs)

    async def ainvoke(
        self,
        system_prompt: str,
        user_prompt: str | None = None,
        context: list[dict] | None = None,
        tools: list[dict] | None = None,
    ) -> Any:
        messages = self._build_messages(system_prompt, user_prompt, context)
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        return await self.async_client.chat.completions.create(**kwargs)

    async def astream(
        self,
        system_prompt: str,
        user_prompt: str | None = None,
        context: list[dict] | None = None,
        tools: list[dict] | None = None,
    ) -> AsyncIterator[Any]:
        messages = self._build_messages(system_prompt, user_prompt, context)
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages, "stream": True}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        stream = await self.async_client.chat.completions.create(**kwargs)
        async for chunk in stream:
            yield chunk

    async def embed(self, texts: list[str]) -> list[list[float]]:
        response = await self.async_client.embeddings.create(
            model=self.settings.embedding_model,
            input=texts,
        )
        return [item.embedding for item in response.data]

    @staticmethod
    def extract_content(response: Any) -> str:
        message = response.choices[0].message
        return message.content or ""

    @staticmethod
    def extract_tool_calls(response: Any) -> list[dict]:
        message = response.choices[0].message
        if not message.tool_calls:
            return []
        return [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in message.tool_calls
        ]

    @staticmethod
    def message_to_dict(response: Any) -> dict:
        message = response.choices[0].message
        result: dict[str, Any] = {"role": "assistant", "content": message.content or ""}
        if message.tool_calls:
            result["tool_calls"] = LLMClient.extract_tool_calls(response)
        return result

    @staticmethod
    def parse_json_response(response: Any) -> Any:
        content = LLMClient.extract_content(response).strip()
        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        return json.loads(content)
