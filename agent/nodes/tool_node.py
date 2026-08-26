import json

from langchain_core.messages import ToolMessage

from common.state import AgentState
from conf.config import Settings
from tools.registry import registry


def create_tool_node(settings: Settings):
    async def tool_executor(state: AgentState) -> dict:
        tool_calls = state.get("tool_calls_pending", [])
        results = []

        for tc in tool_calls:
            func = tc["function"]
            name = func["name"]
            try:
                args = json.loads(func["arguments"])
            except json.JSONDecodeError:
                args = {}

            tool = registry.get(name)
            if tool is None:
                result_msg = ToolMessage(
                    content=f"Error: unknown tool '{name}'",
                    tool_call_id=tc["id"],
                )
            else:
                tool_result = await tool.execute(**args)
                result_msg = ToolMessage(
                    content=tool_result.to_message(),
                    tool_call_id=tc["id"],
                )
            results.append(result_msg)

        return {"messages": results, "tool_calls_pending": []}

    return tool_executor
