from langchain_core.messages import HumanMessage

from agent.llm_client import LLMClient
from agent.prompts import INTENT_ROUTER_PROMPT
from common.state import AgentState
from skills.loader import SkillLoader


def create_intent_router(llm_client: LLMClient, skill_loader: SkillLoader):
    async def intent_router(state: AgentState) -> dict:
        last_message = ""
        for msg in reversed(state["messages"]):
            if isinstance(msg, HumanMessage):
                last_message = str(msg.content)
                break

        intent = "chat"
        try:
            response = await llm_client.ainvoke(
                system_prompt=INTENT_ROUTER_PROMPT,
                user_prompt=last_message,
            )
            result = llm_client.parse_json_response(response)
            intent = result.get("intent", "chat")
        except Exception:
            if any(kw in last_message.lower() for kw in ("计算", "calculate", "文件", "file", "时间", "time")):
                intent = "tool_use"

        matched_skills = skill_loader.match(last_message, intent)
        active_skills = [s.name for s in matched_skills]

        return {"intent": intent, "active_skills": active_skills}

    return intent_router
