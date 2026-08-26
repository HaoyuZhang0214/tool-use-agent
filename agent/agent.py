import uuid
from typing import Any, AsyncIterator

from langchain_core.messages import HumanMessage

from agent.workflow import build_workflow
from common.state import AgentState
from conf.config import Settings


class AgentService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.workflow, self.deps = build_workflow(settings)

    async def astream(
        self,
        message: str,
        session_id: str,
        user_id: str = "default",
    ) -> AsyncIterator[dict[str, Any]]:
        initial_state: AgentState = {
            "user_id": user_id,
            "session_id": session_id,
            "messages": [HumanMessage(content=message)],
            "intent": None,
            "retrieved_memories": [],
            "active_skills": [],
            "tool_calls_pending": [],
            "iteration": 0,
            "final_response": None,
        }

        final_response: str | None = None

        async for event in self.workflow.astream(initial_state, stream_mode="updates"):
            for node_name, node_output in event.items():
                if node_name == "agent":
                    for tc in node_output.get("tool_calls_pending", []):
                        yield {
                            "type": "tool_call",
                            "name": tc["function"]["name"],
                            "args": tc["function"]["arguments"],
                        }
                    if node_output.get("final_response"):
                        final_response = node_output["final_response"]
                        yield {"type": "token", "content": final_response}

                elif node_name == "tool_executor":
                    for msg in node_output.get("messages", []):
                        yield {
                            "type": "tool_result",
                            "content": str(msg.content),
                        }

        if final_response:
            yield {"type": "done", "content": final_response}

    async def invoke(self, message: str, session_id: str, user_id: str = "default") -> str:
        final_response = ""
        async for event in self.astream(message, session_id, user_id):
            if event["type"] == "done":
                final_response = event["content"]
            elif event["type"] == "token":
                final_response = event["content"]
        return final_response

    @staticmethod
    def create_session_id() -> str:
        return str(uuid.uuid4())

    async def get_history(self, session_id: str) -> list[dict]:
        return await self.deps["message_store"].get_session_history(session_id)

    async def health(self) -> dict[str, bool]:
        return {
            "redis": await self.deps["session_cache"].ping(),
            "postgres": await self.deps["message_store"].ping(),
            "vector": await self.deps["vector_memory"].ping(),
        }
