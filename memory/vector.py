from sqlalchemy import select, text

from agent.llm_client import LLMClient
from conf.config import Settings
from db import get_session_factory
from db.models import Memory


class VectorMemory:
    def __init__(self, settings: Settings, llm_client: LLMClient):
        self.settings = settings
        self.llm_client = llm_client
        self._factory = get_session_factory(settings)

    async def search(self, user_id: str, query: str, top_k: int | None = None) -> list[str]:
        top_k = top_k or self.settings.memory_top_k
        embeddings = await self.llm_client.embed([query])
        embedding = embeddings[0]

        async with self._factory() as db:
            result = await db.execute(
                select(Memory.content)
                .where(Memory.user_id == user_id)
                .order_by(Memory.embedding.cosine_distance(embedding))
                .limit(top_k)
            )
            return [row[0] for row in result.all()]

    async def store(self, user_id: str, contents: list[str], source_session: str | None = None) -> None:
        if not contents:
            return
        embeddings = await self.llm_client.embed(contents)
        async with self._factory() as db:
            for content, embedding in zip(contents, embeddings):
                db.add(
                    Memory(
                        user_id=user_id,
                        content=content,
                        embedding=embedding,
                        source_session=source_session,
                    )
                )
            await db.commit()

    async def ping(self) -> bool:
        try:
            async with self._factory() as db:
                await db.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
