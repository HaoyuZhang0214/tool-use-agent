import json
from typing import Any

import redis.asyncio as aioredis

from conf.config import Settings


class SessionCache:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._redis: aioredis.Redis | None = None

    async def connect(self) -> None:
        if self._redis is None:
            self._redis = aioredis.from_url(self.settings.redis_url, decode_responses=True)

    async def close(self) -> None:
        if self._redis:
            await self._redis.close()
            self._redis = None

    def _key(self, session_id: str) -> str:
        return f"session:{session_id}"

    async def get_messages(self, session_id: str) -> list[dict] | None:
        await self.connect()
        data = await self._redis.get(self._key(session_id))
        if data:
            return json.loads(data)
        return None

    async def set_messages(self, session_id: str, messages: list[dict]) -> None:
        await self.connect()
        await self._redis.set(
            self._key(session_id),
            json.dumps(messages, ensure_ascii=False),
            ex=self.settings.session_ttl,
        )

    async def ping(self) -> bool:
        try:
            await self.connect()
            return await self._redis.ping()
        except Exception:
            return False

    def serialize_messages(self, messages: list[Any]) -> list[dict]:
        result = []
        for msg in messages:
            if isinstance(msg, dict):
                result.append(msg)
            elif hasattr(msg, "model_dump"):
                result.append(msg.model_dump())
            elif hasattr(msg, "dict"):
                result.append(msg.dict())
            else:
                entry: dict[str, Any] = {"role": getattr(msg, "type", "unknown"), "content": str(msg.content)}
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    entry["tool_calls"] = [
                        {
                            "id": tc.get("id") if isinstance(tc, dict) else tc.id,
                            "type": "function",
                            "function": {
                                "name": tc["function"]["name"] if isinstance(tc, dict) else tc.function.name,
                                "arguments": tc["function"]["arguments"] if isinstance(tc, dict) else tc.function.arguments,
                            },
                        }
                        for tc in msg.tool_calls
                    ]
                result.append(entry)
        return result
