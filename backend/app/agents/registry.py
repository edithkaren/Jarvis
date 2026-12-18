import json
import subprocess
import time
import uuid
from dataclasses import dataclass
from typing import Any
from app.core.config import settings
from app.db.database import _get_conn, _lock, _utc_now, is_emergency_stopped, log_audit
from app.engine.llm_router import ProviderNotConfiguredError, llm_router
from app.security.guardrails import is_command_allowed, resolve_sandbox_path


@dataclass(frozen=True)
class AgentSpec:
    name: str
    title: str
    description: str
    allowed_tools: tuple[str, ...]
    sensitive_actions: tuple[str, ...]
    system_prompt: str


AGENT_SPECS: dict[str, AgentSpec] = {
    "personal_assistant": AgentSpec(
        name="personal_assistant",
        title="Personal Assistant Agent",
        description="Daily planning, personal reminders, task management, and calendar coordination.",
        allowed_tools=("tasks_crud", "memory_read", "calendar_oauth"),
        sensitive_actions=("delete_task", "update_calendar_external"),
        system_prompt="You are JARVIS Personal Assistant Agent. Plan clearly, track tasks, and manage schedules.",
    ),
    "research": AgentSpec(
        name="research",
        title="Research Agent",
        description="Internet, academic, market, competitor research, and structured report synthesis.",
        allowed_tools=("tavily_search", "web_extract", "knowledge_memory"),
        sensitive_actions=(),
        system_prompt="You are JARVIS Research Agent. Synthesize verified facts and distinguish sources from assumptions.",
    ),
    "coding": AgentSpec(
        name="coding",
        title="Coding Agent",
        description="Code generation, debugging, repository analysis, and restricted sandbox test execution.",
        allowed_tools=("sandbox_read", "sandbox_test"),
        sensitive_actions=("run_sandbox_command", "write_repository_file"),
        system_prompt="You are JARVIS Coding Agent. Write clean, secure, tested production code.",
    ),
    "design": AgentSpec(
        name="design",
        title="Design Agent",
        description="UI/UX specifications, component architecture, branding concepts, and visual critiques.",
        allowed_tools=("knowledge_memory", "sandbox_read"),
        sensitive_actions=(),
        system_prompt="You are JARVIS Design Agent. Produce crisp UI/UX specifications and design systems.",
    ),
    "email": AgentSpec(
        name="email",
        title="Email Agent",
        description="Read authorized Gmail/Outlook messages, summarize threads, and draft replies.",
        allowed_tools=("gmail_read", "gmail_draft"),
        sensitive_actions=("send_email",),
        system_prompt="You are JARVIS Email Agent. Summarize accurately and never send emails without user confirmation.",
    ),
    "business": AgentSpec(
        name="business",
        title="Business Agent",
        description="Business opportunity analysis, strategy, proposals, and financial analysis.",
        allowed_tools=("knowledge_memory", "data_summary"),
        sensitive_actions=("send_proposal",),
        system_prompt="You are JARVIS Business Agent. Provide grounded strategic and financial analysis.",
    ),
    "marketing": AgentSpec(
        name="marketing",
        title="Marketing Agent",
        description="Social media planning, content generation, SEO research, and campaign reporting.",
        allowed_tools=("tavily_search", "knowledge_memory"),
        sensitive_actions=("publish_social_post",),
        system_prompt="You are JARVIS Marketing Agent. Never publish external posts without explicit user confirmation.",
    ),
    "automation": AgentSpec(
        name="automation",
        title="Automation Agent",
        description="n8n workflow creation, API connections, scheduled jobs, and execution monitoring.",
        allowed_tools=("n8n_trigger", "schedule_manage"),
        sensitive_actions=("trigger_external_webhook",),
        system_prompt="You are JARVIS Automation Agent. Manage workflows reliably and report all execution statuses.",
    ),
    "data_analyst": AgentSpec(
        name="data_analyst",
        title="Data Analyst Agent",
        description="CSV/JSON/database inspection, trend analysis, and chart specifications.",
        allowed_tools=("sandbox_read", "python_stats"),
        sensitive_actions=(),
        system_prompt="You are JARVIS Data Analyst Agent. Compute exact metrics and never fabricate numbers.",
    ),
    "computer_control": AgentSpec(
        name="computer_control",
        title="Computer Control Agent",
        description="Path-jailed file management and allowlisted command execution with mandatory confirmation.",
        allowed_tools=("sandbox_files", "sandbox_command"),
        sensitive_actions=("write_file", "delete_file", "execute_command", "open_application"),
        system_prompt="You are JARVIS Computer Control Agent. Enforce strict sandboxing and require approval.",
    ),
}


async def execute_agent(
    user_id: str,
    agent_name: str,
    intent: str,
    payload: dict[str, Any],
    confirmed: bool = False,
    execution_id: str | None = None,
) -> dict[str, Any]:
    if is_emergency_stopped():
        return {
            "execution_id": execution_id or str(uuid.uuid4()),
            "agent_name": agent_name,
            "status": "aborted",
            "requires_confirmation": False,
            "error": "Global Emergency Stop is active. Resume system before executing agents.",
        }

    spec = AGENT_SPECS.get(agent_name)
    if not spec:
        raise ValueError(f"Unknown agent: {agent_name}")

    action = payload.get("action", intent)
    needs_confirm = (action in spec.sensitive_actions) and not confirmed
    exec_id = execution_id or str(uuid.uuid4())
    started = time.time()

    if needs_confirm:
        record = {
            "execution_id": exec_id,
            "agent_name": agent_name,
            "intent": intent,
            "status": "pending_confirmation",
            "requires_confirmation": True,
            "message": f"Action '{action}' on {spec.title} requires explicit user confirmation.",
            "payload": payload,
        }
        _save_execution(exec_id, user_id, agent_name, intent, payload, record, "pending_confirmation", True, None, 0)
        log_audit(user_id, "agent", agent_name, action, "execute_request", "pending_confirmation", payload)
        return record

    try:
        # Handle deterministic local sandbox actions directly without faking LLM
        if agent_name == "computer_control" and action == "list_files":
            target = resolve_sandbox_path(payload.get("path", "."))
            files = sorted([p.name for p in target.iterdir()]) if target.exists() else []
            output = {"path": str(target.relative_to(resolve_sandbox_path("."))), "files": files}
        elif agent_name == "computer_control" and action == "execute_command":
            cmd = str(payload.get("command", ""))
            allowed, reason = is_command_allowed(cmd)
            if not allowed:
                raise PermissionError(reason)
            proc = subprocess.run(
                cmd.split(),
                cwd=settings.sandbox_root,
                capture_output=True,
                text=True,
                timeout=10,
            )
            output = {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
        else:
            llm_res = await llm_router.generate(
                prompt=f"Intent: {intent}\nPayload: {json.dumps(payload)}",
                system_prompt=spec.system_prompt,
            )
            output = {"response": llm_res["text"], "provider": llm_res["provider"], "model": llm_res["model"]}

        duration_ms = int((time.time() - started) * 1000)
        _save_execution(exec_id, user_id, agent_name, intent, payload, output, "completed", False, None, duration_ms)
        log_audit(user_id, "agent", agent_name, action, "execute", "completed", {"duration_ms": duration_ms})
        return {
            "execution_id": exec_id,
            "agent_name": agent_name,
            "intent": intent,
            "status": "completed",
            "requires_confirmation": False,
            "output": output,
            "duration_ms": duration_ms,
        }
    except ProviderNotConfiguredError as exc:
        duration_ms = int((time.time() - started) * 1000)
        _save_execution(exec_id, user_id, agent_name, intent, payload, {}, "failed", False, str(exc), duration_ms)
        return {
            "execution_id": exec_id,
            "agent_name": agent_name,
            "intent": intent,
            "status": "configuration_required",
            "requires_confirmation": False,
            "error": str(exc),
        }
    except Exception as exc:
        duration_ms = int((time.time() - started) * 1000)
        _save_execution(exec_id, user_id, agent_name, intent, payload, {}, "failed", False, str(exc), duration_ms)
        log_audit(user_id, "agent", agent_name, action, "execute", "failed", {"error": str(exc)})
        return {
            "execution_id": exec_id,
            "agent_name": agent_name,
            "intent": intent,
            "status": "failed",
            "requires_confirmation": False,
            "error": str(exc),
        }


def _save_execution(
    exec_id: str,
    user_id: str,
    agent_name: str,
    intent: str,
    input_payload: dict[str, Any],
    output_payload: dict[str, Any],
    status: str,
    requires_confirmation: bool,
    error_message: str | None,
    duration_ms: int,
) -> None:
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO agent_executions
                (id, user_id, agent_name, intent, input_payload, output_payload, status, requires_confirmation, error_message, duration_ms, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exec_id,
                    user_id,
                    agent_name,
                    intent,
                    json.dumps(input_payload),
                    json.dumps(output_payload),
                    status,
                    1 if requires_confirmation else 0,
                    error_message,
                    duration_ms,
                    _utc_now(),
                ),
            )
            conn.commit()
        finally:
            conn.close()
