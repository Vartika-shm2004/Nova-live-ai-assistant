import os
import sys
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assistant.agent import Agent

app = FastAPI(title="Live AI Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sessions: dict[str, Agent] = {}


class ChatRequest(BaseModel):
    message: str
    session_id: str = ""


class ChatResponse(BaseModel):
    response: str
    session_id: str


@app.get("/")
async def root():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    sid = req.session_id or str(uuid.uuid4())
    if sid not in sessions:
        sessions[sid] = Agent()
    agent = sessions[sid]
    try:
        resp = agent.run(req.message)
        return ChatResponse(response=resp, session_id=sid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/clear")
async def clear(session_id: str = ""):
    if session_id in sessions:
        sessions[sid].clear_memory()
    return {"status": "ok"}


@app.get("/api/history")
async def history(session_id: str = ""):
    if session_id in sessions:
        msgs = sessions[sid].memory.get_recent_conversation(limit=50)
        return {"history": msgs}
    return {"history": []}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "127.0.0.1")
    print(f"Open http://localhost:{port} in your browser")
    uvicorn.run(app, host=host, port=port)
