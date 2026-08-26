from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from conf.config import Settings
from db import get_session_factory
from db.models import Message, Session, User


def _to_langchain_messages(rows: list[Message]) -> list[Any]:
    messages = []
    for row in rows:
        if row.role == "user":
            messages.append(HumanMessage(content=row.content or ""))
        elif row.role == "assistant":
            kwargs: dict[str, Any] = {"content": row.content or ""}
            if row.tool_calls:
                kwargs["tool_calls"] = row.tool_calls
            messages.append(AIMessage(**kwargs))
        elif row.role == "tool":
            messages.append(ToolMessage(content=row.content or "", tool_call_id=row.tool_calls.get("id", "") if row.tool_calls else ""))
        elif row.role == "system":
            messages.append(SystemMessage(content=row.content or ""))
    return messages


def _message_to_row(session_id: str, msg: Any) -> Message:
    role = "user"
    content = ""
    tool_calls = None

    if isinstance(msg, dict):
        role = msg.get("role", "user")
        content = msg.get("content", "")
        tool_calls = msg.get("tool_calls")
    elif isinstance(msg, HumanMessage):
        role, content = "user", str(msg.content)
    elif isinstance(msg, AIMessage):
        role, content = "assistant", str(msg.content)
        if msg.tool_calls:
            tool_calls = msg.tool_calls
    elif isinstance(msg, ToolMessage):
        role, content = "tool", str(msg.content)
        tool_calls = {"id": msg.tool_call_id}
    elif isinstance(msg, SystemMessage):
        role, content = "system", str(msg.content)

    return Message(session_id=session_id, role=role, content=content, tool_calls=tool_calls)


class MessageStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._factory = get_session_factory(settings)

    async def ensure_user(self, user_id: str) -> None:
        async with self._factory() as db:
            await db.execute(
                insert(User).values(user_id=user_id).on_conflict_do_nothing(index_elements=["user_id"])
            )
            await db.commit()

    async def ensure_session(self, session_id: str, user_id: str) -> None:
        await self.ensure_user(user_id)
        async with self._factory() as db:
            await db.execute(
                insert(Session)
                .values(session_id=session_id, user_id=user_id)
                .on_conflict_do_nothing(index_elements=["session_id"])
            )
            await db.commit()

    async def load_messages(self, session_id: str, limit: int = 50) -> list[Any]:
        async with self._factory() as db:
            result = await db.execute(
                select(Message)
                .where(Message.session_id == session_id)
                .order_by(Message.created_at.desc())
                .limit(limit)
            )
            rows = list(reversed(result.scalars().all()))
            return _to_langchain_messages(rows)

    async def save_messages(self, session_id: str, user_id: str, messages: list[Any]) -> None:
        await self.ensure_session(session_id, user_id)
        async with self._factory() as db:
            result = await db.execute(
                select(Message).where(Message.session_id == session_id)
            )
            existing_count = len(result.scalars().all())
        new_messages = messages[existing_count:]
        if not new_messages:
            return
        async with self._factory() as db:
            for msg in new_messages:
                db.add(_message_to_row(session_id, msg))
            await db.commit()

    async def get_session_history(self, session_id: str) -> list[dict]:
        async with self._factory() as db:
            result = await db.execute(
                select(Message)
                .where(Message.session_id == session_id)
                .order_by(Message.created_at)
            )
            rows = result.scalars().all()
            return [
                {
                    "role": r.role,
                    "content": r.content,
                    "tool_calls": r.tool_calls,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]

    async def ping(self) -> bool:
        try:
            async with self._factory() as db:
                await db.execute(select(1))
            return True
        except Exception:
            return False
