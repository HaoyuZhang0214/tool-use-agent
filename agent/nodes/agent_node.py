from langchain_core.messages import AIMessage, HumanMessage

from agent.llm_client import LLMClient
from agent.prompts import AGENT_SYSTEM_PROMPT
from common.state import AgentState
from conf.config import Settings
from skills.loader import SkillLoader
from tools.registry import registry


def create_agent_node(llm_client: LLMClient, skill_loader: SkillLoader, settings: Settings):
    async def agent_node(state: AgentState) -> dict:
        skill_names = state.get("active_skills", [])
        all_skills = skill_loader._skills
        matched = [s for s in all_skills if s.name in skill_names]
        skill_context = skill_loader.format_skills(matched)

        memories = state.get("retrieved_memories", [])
        memory_context = ""
        if memories:
            memory_context = "## Retrieved Memories\n" + "\n".join(f"- {m}" for m in memories)

        system_prompt = AGENT_SYSTEM_PROMPT.format(
            skill_context=skill_context,
            memory_context=memory_context,
        )

        context_messages = []
        for msg in state["messages"]:
            if isinstance(msg, HumanMessage):
                context_messages.append({"role": "user", "content": str(msg.content)})
            elif isinstance(msg, AIMessage):
                entry: dict = {"role": "assistant", "content": str(msg.content)}
                if msg.tool_calls:
                    entry["tool_calls"] = msg.tool_calls
                context_messages.append(entry)
            elif hasattr(msg, "type") and msg.type == "tool":
                context_messages.append(
                    {"role": "tool", "content": str(msg.content), "tool_call_id": msg.tool_call_id}
                )

        tools = registry.to_openai_schemas() if state.get("intent") in ("tool_use", "chat", "skill_invoke") else None

        response = await llm_client.ainvoke(
            system_prompt=system_prompt,
            context=context_messages or None,
            tools=tools,
        )

        assistant_msg = llm_client.message_to_dict(response)
        tool_calls = llm_client.extract_tool_calls(response)

        updates: dict = {
            "messages": [AIMessage(content=assistant_msg["content"], tool_calls=assistant_msg.get("tool_calls"))],
            "iteration": state.get("iteration", 0) + 1,
        }

        if tool_calls:
            updates["tool_calls_pending"] = tool_calls
        else:
            updates["final_response"] = assistant_msg["content"]
            updates["tool_calls_pending"] = []

        return updates

    return agent_node
