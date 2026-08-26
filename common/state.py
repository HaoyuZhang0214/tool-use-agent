from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    user_id: str
    session_id: str
    messages: Annotated[list[AnyMessage], add_messages]
    intent: str | None
    retrieved_memories: list[str]
    active_skills: list[str]
    tool_calls_pending: list[dict]
    iteration: int
    final_response: str | None
