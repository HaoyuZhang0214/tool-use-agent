from langgraph.graph import END, StateGraph

from agent.llm_client import LLMClient
from agent.nodes.agent_node import create_agent_node
from agent.nodes.memory_node import create_memory_retrieve_node, create_memory_store_node
from agent.nodes.router import create_intent_router
from agent.nodes.tool_node import create_tool_node
from common.state import AgentState
from conf.config import Settings
from memory.session import SessionCache
from memory.store import MessageStore
from memory.vector import VectorMemory
from skills.loader import SkillLoader
from tools import registry  # noqa: F401 — register builtin tools


def _make_should_continue(max_iterations: int):
    def _should_continue(state: AgentState) -> str:
        if state.get("tool_calls_pending"):
            if state.get("iteration", 0) >= max_iterations:
                return "memory_store"
            return "tool_executor"
        return "memory_store"

    return _should_continue


def _make_after_tools(max_iterations: int):
    def _after_tools(state: AgentState) -> str:
        if state.get("iteration", 0) >= max_iterations:
            return "memory_store"
        return "agent"

    return _after_tools


def build_workflow(settings: Settings):
    llm_client = LLMClient(settings)
    skill_loader = SkillLoader(settings)
    session_cache = SessionCache(settings)
    message_store = MessageStore(settings)
    vector_memory = VectorMemory(settings, llm_client)

    graph = StateGraph(AgentState)

    graph.add_node("intent_router", create_intent_router(llm_client, skill_loader))
    graph.add_node("memory_retrieve", create_memory_retrieve_node(session_cache, message_store, vector_memory))
    graph.add_node("agent", create_agent_node(llm_client, skill_loader, settings))
    graph.add_node("tool_executor", create_tool_node(settings))
    graph.add_node("memory_store", create_memory_store_node(llm_client, session_cache, message_store, vector_memory, settings))

    graph.set_entry_point("intent_router")
    graph.add_edge("intent_router", "memory_retrieve")
    graph.add_edge("memory_retrieve", "agent")
    graph.add_conditional_edges("agent", _make_should_continue(settings.max_iterations), {
        "tool_executor": "tool_executor",
        "memory_store": "memory_store",
    })
    graph.add_conditional_edges("tool_executor", _make_after_tools(settings.max_iterations), {
        "agent": "agent",
        "memory_store": "memory_store",
    })
    graph.add_edge("memory_store", END)

    compiled = graph.compile()

    return compiled, {
        "llm_client": llm_client,
        "session_cache": session_cache,
        "message_store": message_store,
        "vector_memory": vector_memory,
        "skill_loader": skill_loader,
    }
