import json
import uuid
import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from app.agents.registry import execute_agent
from app.api.deps import get_current_user
from app.core.config import settings
from app.db.database import _get_conn, _lock, _utc_now, log_audit
from app.engine.memory_service import memory_service
from app.integrations.registry import build_oauth_authorize_url, list_integrations_status
from app.schemas.models import AutomationCreate, MemoryCreate, TaskCreate, TaskUpdate, VoiceSynthesizeRequest
from app.security.guardrails import resolve_sandbox_path

router = APIRouter()


@router.get("/api/memory")
async def get_memories(
    tier: str | None = Query(default=None),
    q: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return {"memories": memory_service.list_memories(user["user_id"], tier=tier, query=q)}


@router.post("/api/memory")
async def create_memory(req: MemoryCreate, user: dict = Depends(get_current_user)):
    mem = memory_service.add_memory(
        user_id=user["user_id"],
        tier=req.tier,
        content=req.content,
        summary=req.summary,
        source_type=req.source_type,
        metadata=req.metadata,
    )
    log_audit(user["user_id"], "memory", user["user_id"], mem["id"], "create_memory", "completed", {"tier": req.tier})
    return mem


@router.delete("/api/memory/{memory_id}")
async def remove_memory(memory_id: str, user: dict = Depends(get_current_user)):
    deleted = memory_service.delete_memory(user["user_id"], memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"deleted": True, "id": memory_id}


@router.get("/api/tasks")
async def list_tasks(user: dict = Depends(get_current_user)):
    with _lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM tasks WHERE user_id = ? ORDER BY created_at DESC",
                (user["user_id"],),
            ).fetchall()
        finally:
            conn.close()
    return {"tasks": [dict(r) for r in rows]}


@router.post("/api/tasks")
async def create_task(req: TaskCreate, user: dict = Depends(get_current_user)):
    task_id = str(uuid.uuid4())
    now = _utc_now()
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT INTO tasks (id, user_id, title, description, status, priority, assigned_agent, due_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?)
                """,
                (task_id, user["user_id"], req.title, req.description, req.priority, req.assigned_agent, req.due_at, now, now),
            )
            conn.commit()
        finally:
            conn.close()
    return {"id": task_id, "title": req.title, "status": "pending", "priority": req.priority, "created_at": now}


@router.patch("/api/tasks/{task_id}")
async def update_task(task_id: str, req: TaskUpdate, user: dict = Depends(get_current_user)):
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided for update.")
    updates["updated_at"] = _utc_now()
    assignments = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [task_id, user["user_id"]]
    with _lock:
        conn = _get_conn()
        try:
            cur = conn.execute(f"UPDATE tasks SET {assignments} WHERE id = ? AND user_id = ?", values)
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Task not found.")
        finally:
            conn.close()
    return {"updated": True, "id": task_id, **updates}


@router.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str, user: dict = Depends(get_current_user)):
    with _lock:
        conn = _get_conn()
        try:
            cur = conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user["user_id"]))
            conn.commit()
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="Task not found.")
        finally:
            conn.close()
    return {"deleted": True, "id": task_id}


@router.get("/api/automation")
async def list_automations(user: dict = Depends(get_current_user)):
    with _lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM automation_workflows WHERE user_id = ? ORDER BY created_at DESC",
                (user["user_id"],),
            ).fetchall()
        finally:
            conn.close()
    return {"workflows": [dict(r) for r in rows]}


@router.post("/api/automation")
async def create_automation(req: AutomationCreate, user: dict = Depends(get_current_user)):
    wf_id = str(uuid.uuid4())
    now = _utc_now()
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT INTO automation_workflows (id, user_id, name, trigger_type, cron_expr, n8n_webhook_url, config, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (wf_id, user["user_id"], req.name, req.trigger_type, req.cron_expr, req.n8n_webhook_url, json.dumps(req.config), now),
            )
            conn.commit()
        finally:
            conn.close()
    return {"id": wf_id, "name": req.name, "trigger_type": req.trigger_type, "is_active": True}


@router.post("/api/research")
async def run_research(payload: dict, user: dict = Depends(get_current_user)):
    query = str(payload.get("query", "")).strip()
    if not query:
        raise HTTPException(status_code=400, detail="Research query is required.")
    return await execute_agent(user["user_id"], "research", "internet_research", {"query": query})


@router.get("/api/integrations")
async def get_integrations(user: dict = Depends(get_current_user)):
    return {"integrations": list_integrations_status(user["user_id"])}


@router.post("/api/integrations/{provider}/connect")
async def connect_integration(provider: str, payload: dict, user: dict = Depends(get_current_user)):
    redirect_uri = payload.get("redirect_uri", "http://localhost:3000/integrations/callback")
    try:
        return build_oauth_authorize_url(provider, redirect_uri, state=user["user_id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/files")
async def list_sandbox_files(user: dict = Depends(get_current_user)):
    root = resolve_sandbox_path(".")
    files = [{"name": p.name, "size_bytes": p.stat().st_size} for p in sorted(root.iterdir()) if p.is_file()]
    return {"files": files}


@router.post("/api/files")
async def upload_sandbox_file(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    safe_name = (file.filename or "upload.txt").replace("/", "_").replace("..", "_")
    dest = resolve_sandbox_path(safe_name)
    content = await file.read()
    dest.write_bytes(content)
    log_audit(user["user_id"], "files", user["user_id"], safe_name, "upload", "completed", {"size_bytes": len(content)})
    return {"filename": safe_name, "size_bytes": len(content)}


@router.post("/api/voice/synthesize")
async def synthesize_voice(req: VoiceSynthesizeRequest, user: dict = Depends(get_current_user)):
    if not settings.elevenlabs_api_key:
        return {
            "status": "browser_fallback",
            "message": "ELEVENLABS_API_KEY is not configured; use browser Web Speech Synthesis.",
            "text": req.text,
        }
    voice_id = req.voice_id or settings.elevenlabs_voice_id
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            url,
            headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json"},
            json={"text": req.text, "model_id": "eleven_multilingual_v2"},
        )
        resp.raise_for_status()
        return Response(content=resp.content, media_type="audio/mpeg")
