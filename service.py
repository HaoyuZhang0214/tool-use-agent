import logging
import uvicorn
from db import init_db
from pydantic import BaseModel
from agent.agent import AgentService
from contextlib import asynccontextmanager
from conf.config import Settings, get_settings
from fastapi import FastAPI, WebSocket, WebSocketDisconnect


logger = logging.getLogger(__name__)

agent_service: AgentService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent_service
    settings = get_settings()
    try:
        await init_db(settings)
    except Exception as exc:
        logger.warning("Database init failed (will retry on requests): %s", exc)
    agent_service = AgentService(settings)
    yield
    cache = agent_service.deps["session_cache"]
    await cache.close()


app = FastAPI(title="Tool Use Agent", lifespan=lifespan)


class CreateSessionRequest(BaseModel):
    user_id: str = "default"


class CreateSessionResponse(BaseModel):
    session_id: str
    user_id: str


class ChatRequest(BaseModel):
    message: str
    user_id: str = "default"


@app.get("/health")
async def health():
    if agent_service is None:
        return {"status": "starting"}
    checks = await agent_service.health()
    all_ok = all(checks.values())
    return {"status": "ok" if all_ok else "degraded", "checks": checks}


@app.post("/sessions", response_model=CreateSessionResponse)
async def create_session(req: CreateSessionRequest):
    session_id = AgentService.create_session_id()
    if agent_service:
        await agent_service.deps["message_store"].ensure_session(session_id, req.user_id)
    return CreateSessionResponse(session_id=session_id, user_id=req.user_id)


@app.get("/sessions/{session_id}/history")
async def get_history(session_id: str):
    if agent_service is None:
        return {"messages": []}
    messages = await agent_service.get_history(session_id)
    return {"session_id": session_id, "messages": messages}


@app.post("/chat/{session_id}")
async def chat(session_id: str, req: ChatRequest):
    if agent_service is None:
        return {"error": "Agent not ready"}
    response = await agent_service.invoke(req.message, session_id, req.user_id)
    return {"session_id": session_id, "response": response}


@app.websocket("/chat/{session_id}")
async def chat_ws(websocket: WebSocket, session_id: str):
    await websocket.accept()
    if agent_service is None:
        await websocket.send_json({"type": "error", "content": "Agent not ready"})
        await websocket.close()
        return

    try:
        while True:
            data = await websocket.receive_json()
            message = data.get("message", "")
            user_id = data.get("user_id", "default")

            await agent_service.deps["message_store"].ensure_session(session_id, user_id)

            async for event in agent_service.astream(message, session_id, user_id):
                await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.exception("WebSocket error")
        await websocket.send_json({"type": "error", "content": str(exc)})
        await websocket.close(code=1011, reason="Internal Server Error")


if __name__ == "__main__":
    uvicorn.run("service:app", host="0.0.0.0", port=8000, reload=True)
