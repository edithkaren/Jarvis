export type JarvisView =
  | "dashboard"
  | "chat"
  | "voice"
  | "agents"
  | "automation"
  | "research"
  | "knowledge"
  | "integrations"
  | "tasks"
  | "memory"
  | "settings";

export interface SystemStatus {
  status: "operational" | "stopped";
  emergency_stop: boolean;
  version: string;
  environment: string;
  available_llm_providers: string[];
  readiness: Record<string, boolean>;
}

export interface AgentInfo {
  name: string;
  title: string;
  description: string;
  allowed_tools: string[];
  sensitive_actions: string[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  agent_name?: string;
  model?: string;
  status?: string;
  created_at: string;
}

export interface MemoryItem {
  id: string;
  tier: "short_term" | "long_term" | "knowledge";
  content: string;
  summary: string;
  source_type: "verified" | "retrieved" | "assumption";
  score?: number;
  created_at: string;
}

export interface TaskItem {
  id: string;
  title: string;
  description: string;
  status: "pending" | "in_progress" | "completed" | "cancelled";
  priority: "low" | "medium" | "high" | "critical";
  assigned_agent: string;
  due_at?: string | null;
  created_at: string;
}

export interface IntegrationItem {
  provider: string;
  name: string;
  auth_type: "oauth2" | "api_key";
  status: "connected" | "ready_for_auth" | "configuration_required";
  scopes: string[];
  required_env: string[];
}

export interface AuditLogItem {
  id: string;
  event_type: string;
  actor: string;
  resource: string;
  action: string;
  status: string;
  created_at: string;
}
