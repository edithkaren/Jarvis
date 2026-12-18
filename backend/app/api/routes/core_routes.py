import json
from fastapi import APIRouter, Depends, HTTPException, Query
from app.agents.registry import AGENT_SPECS, execute_agent
from app.api.deps import get_current_user
from app.core.config import settings
from app.db.database import _get_conn, _lock, is_emergency_stopped, log_audit, set_emergency_stop
from app.engine.intelligence import intelligence_engine
from app.engine.llm_router import llm_router
from app.schemas.models import (
    AgentExecuteRequest,
    ChatRequest,
    EmergencyStopRequest,
    SessionRequest,
)
from app.security.crypto import create_session_token

router = APIRouter()


@router.post("/api/auth/session")
async def create_session(req: SessionRequest):
    token = create_session_token(user_id=req.user_id, role=req.role)
    log_audit(req.user_id, "auth", req.user_id, "session", "create_session", "success", {"role": req.role})
    return {"access_token": token, "token_type": "bearer", "user_id": req.user_id, "role": req.role}


@router.get("/api/auth/session")
async def get_session(user: dict = Depends(get_current_user)):
    return {"authenticated": True, **user}


@router.post("/api/chat")
async def post_chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    return await intelligence_engine.process_chat(
        user_id=user["user_id"],
        message=req.message,
        conversation_id=req.conversation_id,
        preferred_provider=req.preferred_provider,
        preferred_agent=req.preferred_agent,
    )


@router.get("/api/chat")
async def get_chat_history(
    conversation_id: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    with _lock:
        conn = _get_conn()
        try:
            convs = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM conversations WHERE user_id = ? ORDER BY updated_at DESC LIMIT 25",
                    (user["user_id"],),
                ).fetchall()
            ]
            msgs = []
            if conversation_id:
                msgs = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM messages WHERE user_id = ? AND conversation_id = ? ORDER BY created_at ASC",
                        (user["user_id"], conversation_id),
                    ).fetchall()
                ]
        finally:
            conn.close()
    return {"conversations": convs, "messages": msgs}


@router.get("/api/agents")
async def list_agents(user: dict = Depends(get_current_user)):
    return {
        "agents": [
            {
                "name": s.name,
                "title": s.title,
                "description": s.description,
                "allowed_tools": list(s.allowed_tools),
                "sensitive_actions": list(s.sensitive_actions),
            }
            for s in AGENT_SPECS.values()
        ]
    }


@router.post("/api/agents/execute")
async def run_agent(req: AgentExecuteRequest, user: dict = Depends(get_current_user)):
    try:
        return await execute_agent(
            user_id=user["user_id"],
            agent_name=req.agent_name,
            intent=req.intent,
            payload=req.payload,
            confirmed=req.confirmed,
            execution_id=req.execution_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/system/status")
async def system_status():
    return {
        "status": "stopped" if is_emergency_stopped() else "operational",
        "emergency_stop": is_emergency_stopped(),
        "version": settings.version,
        "environment": settings.environment,
        "available_llm_providers": llm_router.available_providers(),
        "readiness": settings.provider_readiness(),
    }


@router.post("/api/system/status")
async def toggle_emergency_stop(req: EmergencyStopRequest, user: dict = Depends(get_current_user)):
    stopped = set_emergency_stop(req.emergency_stop, user["user_id"])
    return {"emergency_stop": stopped, "status": "stopped" if stopped else "operational"}


@router.get("/api/audit")
async def get_audit_logs(limit: int = Query(default=50, le=200), user: dict = Depends(get_current_user)):
    with _lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM audit_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user["user_id"], limit),
            ).fetchall()
        finally:
            conn.close()
    items = []
    for r in rows:
        d = dict(r)
        d["details"] = json.loads(d.get("details") or "{}")
        items.append(d)
    return {"logs": items}
