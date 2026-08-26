from langchain_core.messages import HumanMessage

from agent.llm_client import LLMClient
from agent.prompts import MEMORY_EXTRACT_PROMPT
from common.state import AgentState
from conf.config import Settings
from memory.session import SessionCache
from memory.store import MessageStore
from memory.vector import VectorMemory


def create_memory_retrieve_node(
    session_cache: SessionCache,
    message_store: MessageStore,
    vector_memory: VectorMemory,
):
    async def memory_retrieve(state: AgentState) -> dict:
        session_id = state["session_id"]
        user_id = state["user_id"]
        current_messages = list(state["messages"])

        cached = await session_cache.get_messages(session_id)
        restored: list = []

        if cached:
            from langchain_core.messages import AIMessage

            for m in cached:
                if m["role"] == "user":
                    restored.append(HumanMessage(content=m.get("content", "")))
                elif m["role"] == "assistant":
                    restored.append(AIMessage(content=m.get("content", ""), tool_calls=m.get("tool_calls")))
        elif len(current_messages) <= 1:
            try:
                restored = await message_store.load_messages(session_id)
            except Exception:
                restored = []

        if restored:
            current_messages = restored + current_messages

        last_query = ""
        for msg in reversed(current_messages):
            if isinstance(msg, HumanMessage):
                last_query = str(msg.content)
                break

        retrieved_memories: list[str] = []
        if last_query:
            try:
                retrieved_memories = await vector_memory.search(user_id, last_query)
            except Exception:
                retrieved_memories = []

        return {
            "messages": current_messages,
            "retrieved_memories": retrieved_memories,
        }

    return memory_retrieve


def create_memory_store_node(
    llm_client: LLMClient,
    session_cache: SessionCache,
    message_store: MessageStore,
    vector_memory: VectorMemory,
    settings: Settings,
):
    async def memory_store(state: AgentState) -> dict:
        session_id = state["session_id"]
        user_id = state["user_id"]
        messages = state["messages"]

        try:
            serialized = session_cache.serialize_messages(messages)
            await session_cache.set_messages(session_id, serialized)
            await message_store.save_messages(session_id, user_id, messages)
        except Exception:
            pass

        try:
            conversation_text = "\n".join(
                f"{getattr(m, 'type', 'unknown')}: {m.content}" for m in messages[-6:]
            )
            response = await llm_client.ainvoke(
                system_prompt=MEMORY_EXTRACT_PROMPT,
                user_prompt=conversation_text,
            )
            result = llm_client.parse_json_response(response)
            new_memories = result.get("memories", [])
            if new_memories:
                await vector_memory.store(user_id, new_memories, source_session=session_id)
        except Exception:
            pass

        return {}

    return memory_store
