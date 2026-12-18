from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class SessionRequest(BaseModel):
    user_id: str = "owner"
    role: Literal["user", "admin"] = "user"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=16000)
    conversation_id: Optional[str] = None
    preferred_provider: Optional[Literal["openai", "anthropic", "gemini"]] = None
    preferred_agent: Optional[str] = None
    confirm_execution_id: Optional[str] = None


class MemoryCreate(BaseModel):
    tier: Literal["short_term", "long_term", "knowledge"] = "long_term"
    content: str = Field(..., min_length=1)
    summary: Optional[str] = None
    source_type: Literal["verified", "retrieved", "assumption"] = "verified"
    metadata: dict[str, Any] = Field(default_factory=dict)


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=240)
    description: str = ""
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    assigned_agent: str = "personal_assistant"
    due_at: Optional[str] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[Literal["pending", "in_progress", "completed", "cancelled"]] = None
    priority: Optional[Literal["low", "medium", "high", "critical"]] = None
    due_at: Optional[str] = None


class AgentExecuteRequest(BaseModel):
    agent_name: str
    intent: str
    payload: dict[str, Any] = Field(default_factory=dict)
    confirmed: bool = False
    execution_id: Optional[str] = None


class AutomationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    trigger_type: Literal["manual", "schedule", "webhook"] = "manual"
    cron_expr: Optional[str] = None
    n8n_webhook_url: Optional[str] = None
    config: dict[str, Any] = Field(default_factory=dict)


class EmergencyStopRequest(BaseModel):
    emergency_stop: bool


class VoiceSynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    voice_id: Optional[str] = None
