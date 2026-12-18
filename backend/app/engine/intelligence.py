import json
import uuid
from typing import Any, Optional
from app.agents.registry import AGENT_SPECS
from app.db.database import _get_conn, _lock, _utc_now, is_emergency_stopped, log_audit
from app.engine.llm_router import ProviderNotConfiguredError, llm_router
from app.engine.memory_service import memory_service
from app.security.guardrails import scan_prompt_injection


def classify_intent_and_agent(message: str, preferred_agent: Optional[str] = None) -> tuple[str, str]:
    if preferred_agent and preferred_agent in AGENT_SPECS:
        return "explicit_agent_request", preferred_agent

    lower = message.lower()
    rules = [
        (("email", "gmail", "inbox", "reply", "draft"), ("email_management", "email")),
        (("calendar", "schedule", "remind", "task", "todo", "meeting"), ("personal_planning", "personal_assistant")),
        (("research", "market", "competitor", "news", "latest"), ("research_synthesis", "research")),
        (("code", "bug", "debug", "python", "typescript", "repo", "test"), ("software_engineering", "coding")),
        (("design", "ui", "ux", "brand", "mockup", "layout"), ("design_spec", "design")),
        (("business", "proposal", "strategy", "revenue", "financial"), ("business_strategy", "business")),
        (("marketing", "seo", "social", "campaign", "instagram"), ("marketing_growth", "marketing")),
        (("n8n", "workflow", "webhook", "automate", "cron"), ("workflow_automation", "automation")),
        (("csv", "excel", "dataset", "chart", "trend", "analytics"), ("data_analysis", "data_analyst")),
        (("open app", "file", "terminal", "command", "folder"), ("computer_control", "computer_control")),
    ]
    for keywords, result in rules:
        if any(k in lower for k in keywords):
            return result
    return "general_assistance", "personal_assistant"


class IntelligenceEngine:
    async def process_chat(
        self,
        user_id: str,
        message: str,
        conversation_id: Optional[str] = None,
        preferred_provider: Optional[str] = None,
        preferred_agent: Optional[str] = None,
    ) -> dict[str, Any]:
        if is_emergency_stopped():
            return {
                "status": "aborted",
                "conversation_id": conversation_id,
                "error": "System is in Emergency Stop mode. Resume system operations to continue.",
            }

        flagged, reason = scan_prompt_injection(message)
        if flagged:
            log_audit(user_id, "security", "intelligence_engine", "chat_input", "prompt_guard", "blocked", {"reason": reason})
            return {"status": "blocked", "conversation_id": conversation_id, "error": reason}

        conv_id = conversation_id or str(uuid.uuid4())
        self._ensure_conversation(conv_id, user_id, message[:60])
        self._save_message(conv_id, user_id, "user", message)

        intent, agent_name = classify_intent_and_agent(message, preferred_agent)
        memories = memory_service.list_memories(user_id=user_id, query=message, limit=5)
        memory_context = "\n".join(f"[{m['tier']}/{m['source_type']}] {m['content']}" for m in memories)

        spec = AGENT_SPECS[agent_name]
        system_prompt = (
            f"{spec.system_prompt}\n"
            "Distinguish verified facts, retrieved memory, and assumptions.\n"
            f"Relevant User Memory:\n{memory_context or 'No prior memory retrieved.'}"
        )

        try:
            llm_out = await llm_router.generate(
                prompt=message,
                system_prompt=system_prompt,
                preferred_provider=preferred_provider,
            )
            reply = llm_out["text"]
            self._save_message(conv_id, user_id, "assistant", reply, llm_out["model"], agent_name)
            memory_service.add_memory(user_id, "short_term", f"User asked: {message[:120]} -> Agent: {agent_name}", source_type="verified")
            log_audit(user_id, "chat", agent_name, conv_id, "chat_completion", "completed", {"model": llm_out["model"]})
            return {
                "status": "completed",
                "conversation_id": conv_id,
                "intent": intent,
                "agent_name": agent_name,
                "provider": llm_out["provider"],
                "model": llm_out["model"],
                "retrieved_memories": len(memories),
                "reply": reply,
            }
        except ProviderNotConfiguredError as exc:
            return {
                "status": "configuration_required",
                "conversation_id": conv_id,
                "intent": intent,
                "agent_name": agent_name,
                "retrieved_memories": len(memories),
                "error": str(exc),
            }

    def _ensure_conversation(self, conv_id: str, user_id: str, title: str) -> None:
        now = _utc_now()
        with _lock:
            conn = _get_conn()
            try:
                conn.execute(
                    "INSERT OR IGNORE INTO conversations (id, user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (conv_id, user_id, title, now, now),
                )
                conn.commit()
            finally:
                conn.close()

    def _save_message(
        self,
        conv_id: str,
        user_id: str,
        role: str,
        content: str,
        model_used: Optional[str] = None,
        agent_name: Optional[str] = None,
    ) -> None:
        with _lock:
            conn = _get_conn()
            try:
                conn.execute(
                    """
                    INSERT INTO messages (id, conversation_id, user_id, role, content, model_used, agent_name, metadata, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (str(uuid.uuid4()), conv_id, user_id, role, content, model_used, agent_name, json.dumps({}), _utc_now()),
                )
                conn.commit()
            finally:
                conn.close()


intelligence_engine = IntelligenceEngine()
