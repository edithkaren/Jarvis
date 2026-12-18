import { create } from "zustand";
import { jarvisFetch } from "@/lib/api";
import type {
  AgentInfo,
  AuditLogItem,
  ChatMessage,
  IntegrationItem,
  JarvisView,
  MemoryItem,
  SystemStatus,
  TaskItem,
} from "@/types/jarvis";

interface JarvisState {
  token: string | null;
  userId: string;
  activeView: JarvisView;
  systemStatus: SystemStatus | null;
  agents: AgentInfo[];
  messages: ChatMessage[];
  memories: MemoryItem[];
  tasks: TaskItem[];
  integrations: IntegrationItem[];
  auditLogs: AuditLogItem[];
  coreMode: "idle" | "listening" | "thinking" | "speaking" | "stopped";
  errorBanner: string | null;
  setActiveView: (view: JarvisView) => void;
  setCoreMode: (mode: JarvisState["coreMode"]) => void;
  bootstrapSession: () => Promise<void>;
  refreshAll: () => Promise<void>;
  sendChat: (message: string, preferredAgent?: string) => Promise<void>;
  toggleEmergencyStop: () => Promise<void>;
  createTask: (title: string, priority?: TaskItem["priority"]) => Promise<void>;
  completeTask: (id: string) => Promise<void>;
  addMemory: (tier: MemoryItem["tier"], content: string) => Promise<void>;
}

export const useJarvisStore = create<JarvisState>((set, get) => ({
  token: null,
  userId: "owner",
  activeView: "dashboard",
  systemStatus: null,
  agents: [],
  messages: [],
  memories: [],
  tasks: [],
  integrations: [],
  auditLogs: [],
  coreMode: "idle",
  errorBanner: null,

  setActiveView: (view) => set({ activeView: view }),
  setCoreMode: (coreMode) => set({ coreMode }),

  bootstrapSession: async () => {
    try {
      const auth = await jarvisFetch<{ access_token: string; user_id: string }>(
        "/api/auth/session",
        { method: "POST", body: JSON.stringify({ user_id: "owner", role: "admin" }) }
      );
      set({ token: auth.access_token, userId: auth.user_id, errorBanner: null });
      await get().refreshAll();
    } catch (err) {
      set({ errorBanner: err instanceof Error ? err.message : "Backend connection failed" });
    }
  },

  refreshAll: async () => {
    const { token } = get();
    if (!token) return;
    try {
      const [status, agentsRes, memRes, tasksRes, intRes, auditRes] = await Promise.all([
        jarvisFetch<SystemStatus>("/api/system/status"),
        jarvisFetch<{ agents: AgentInfo[] }>("/api/agents", {}, token),
        jarvisFetch<{ memories: MemoryItem[] }>("/api/memory", {}, token),
        jarvisFetch<{ tasks: TaskItem[] }>("/api/tasks", {}, token),
        jarvisFetch<{ integrations: IntegrationItem[] }>("/api/integrations", {}, token),
        jarvisFetch<{ logs: AuditLogItem[] }>("/api/audit", {}, token),
      ]);
      set({
        systemStatus: status,
        coreMode: status.emergency_stop ? "stopped" : "idle",
        agents: agentsRes.agents,
        memories: memRes.memories,
        tasks: tasksRes.tasks,
        integrations: intRes.integrations,
        auditLogs: auditRes.logs,
        errorBanner: null,
      });
    } catch (err) {
      set({ errorBanner: err instanceof Error ? err.message : "Failed to refresh telemetry" });
    }
  },

  sendChat: async (message, preferredAgent) => {
    const { token, messages } = get();
    if (!token) return;
    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: message,
      created_at: new Date().toISOString(),
    };
    set({ messages: [...messages, userMsg], coreMode: "thinking" });
    try {
      const res = await jarvisFetch<{
        status: string;
        reply?: string;
        error?: string;
        agent_name?: string;
        model?: string;
      }>(
        "/api/chat",
        {
          method: "POST",
          body: JSON.stringify({ message, preferred_agent: preferredAgent }),
        },
        token
      );
      const replyText =
        res.reply ||
        res.error ||
        `Status: ${res.status}. Configure an LLM provider key in backend .env to enable live responses.`;
      const assistantMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: replyText,
        agent_name: res.agent_name,
        model: res.model,
        status: res.status,
        created_at: new Date().toISOString(),
      };
      set((s) => ({ messages: [...s.messages, assistantMsg], coreMode: "idle" }));
      await get().refreshAll();
    } catch (err) {
      set({
        coreMode: "idle",
        errorBanner: err instanceof Error ? err.message : "Chat request failed",
      });
    }
  },

  toggleEmergencyStop: async () => {
    const { token, systemStatus } = get();
    if (!token || !systemStatus) return;
    const next = !systemStatus.emergency_stop;
    await jarvisFetch(
      "/api/system/status",
      { method: "POST", body: JSON.stringify({ emergency_stop: next }) },
      token
    );
    await get().refreshAll();
  },

  createTask: async (title, priority = "medium") => {
    const { token } = get();
    if (!token) return;
    await jarvisFetch("/api/tasks", { method: "POST", body: JSON.stringify({ title, priority }) }, token);
    await get().refreshAll();
  },

  completeTask: async (id) => {
    const { token } = get();
    if (!token) return;
    await jarvisFetch(`/api/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status: "completed" }) }, token);
    await get().refreshAll();
  },

  addMemory: async (tier, content) => {
    const { token } = get();
    if (!token) return;
    await jarvisFetch("/api/memory", { method: "POST", body: JSON.stringify({ tier, content }) }, token);
    await get().refreshAll();
  },
}));
