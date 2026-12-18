"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  Bot,
  Brain,
  CheckSquare,
  Cpu,
  Database,
  Globe,
  MessageSquare,
  Mic,
  Plug,
  Settings,
  ShieldAlert,
  Workflow,
} from "lucide-react";
import { JarvisCore3D } from ".src/components/core/JarvisCore3D.tsx";
import { VoicePanel } from ".src/components/voice/VoicePanel.tsx";
import { useJarvisStore } from ".src/store/useJarvisStore.tsx";
import type { JarvisView } from ".src/types/jarvis.tsx";

const NAV_ITEMS: { id: JarvisView; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "dashboard", label: "Dashboard", icon: Activity },
  { id: "chat", label: "AI Chat", icon: MessageSquare },
  { id: "voice", label: "Voice Assistant", icon: Mic },
  { id: "agents", label: "Agent Center", icon: Bot },
  { id: "automation", label: "Automation Studio", icon: Workflow },
  { id: "research", label: "Research Center", icon: Globe },
  { id: "knowledge", label: "Knowledge Base", icon: Database },
  { id: "integrations", label: "Integrations", icon: Plug },
  { id: "tasks", label: "Task Manager", icon: CheckSquare },
  { id: "memory", label: "Memory Manager", icon: Brain },
  { id: "settings", label: "System Settings", icon: Settings },
];

export default function JarvisHome() {
  const store = useJarvisStore();
  const [input, setInput] = useState("");
  const [taskInput, setTaskInput] = useState("");
  const [memInput, setMemInput] = useState("");

  useEffect(() => {
    store.bootstrapSession();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const text = input;
    setInput("");
    await store.sendChat(text);
  };

  return (
    <div className="flex min-h-screen bg-[radial-gradient(circle_at_top,#0f172a,#030712_70%)]">
      {/* Sidebar */}
      <aside className="w-64 border-r border-cyan-500/20 bg-slate-950/80 p-4 backdrop-blur-xl">
        <div className="mb-6 flex items-center gap-2 border-b border-cyan-500/20 pb-4">
          <Cpu className="h-6 w-6 text-cyan-400" />
          <div>
            <h1 className="text-sm font-bold tracking-[0.2em] text-cyan-300">JARVIS OS</h1>
            <p className="text-[11px] text-slate-400">
              {store.systemStatus ? `v${store.systemStatus.version} :: ${store.systemStatus.status}` : "Connecting..."}
            </p>
          </div>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = store.activeView === item.id;
            return (
              <button
                key={item.id}
                onClick={() => store.setActiveView(item.id)}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                  active
                    ? "border border-cyan-500/40 bg-cyan-500/15 text-cyan-200"
                    : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </nav>

        <button
          onClick={store.toggleEmergencyStop}
          className={`mt-6 flex w-full items-center justify-center gap-2 rounded-lg border px-3 py-2.5 text-xs font-bold uppercase tracking-wider transition ${
            store.systemStatus?.emergency_stop
              ? "border-emerald-500/50 bg-emerald-500/20 text-emerald-300"
              : "border-red-500/50 bg-red-500/20 text-red-300"
          }`}
        >
          <ShieldAlert className="h-4 w-4" />
          {store.systemStatus?.emergency_stop ? "Resume System" : "Emergency Stop"}
        </button>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-6">
        {store.errorBanner && (
          <div className="mb-4 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2 text-xs text-amber-200">
            {store.errorBanner}
          </div>
        )}

        {store.activeView === "dashboard" && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-xl border border-cyan-500/30 bg-slate-950/70 p-4 backdrop-blur-md">
              <JarvisCore3D mode={store.coreMode} />
              <div className="mt-4">
                <VoicePanel />
              </div>
            </div>

            <div className="flex flex-col rounded-xl border border-cyan-500/30 bg-slate-950/70 p-4 backdrop-blur-md lg:col-span-2">
              <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-cyan-300">Command & Conversation</h2>
              <div className="flex-1 space-y-3 overflow-y-auto rounded-lg bg-slate-900/60 p-3 max-h-[340px]">
                {store.messages.length === 0 && (
                  <p className="text-xs text-slate-400">
                    Connected to FastAPI backend. Send a command or configure an LLM API key in backend .env.
                  </p>
                )}
                {store.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-lg p-3 text-xs ${
                      m.role === "user" ? "ml-10 bg-cyan-500/15 text-cyan-100" : "mr-10 bg-slate-800/80 text-slate-200"
                    }`}
                  >
                    <div className="mb-1 text-[10px] uppercase tracking-wider text-slate-400">
                      {m.role} {m.agent_name ? `:: ${m.agent_name}` : ""} {m.model ? `(${m.model})` : ""}
                    </div>
                    {m.content}
                  </div>
                ))}
              </div>
              <form onSubmit={handleSend} className="mt-3 flex gap-2">
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Ask JARVIS to plan, research, code, or automate..."
                  className="flex-1 rounded-lg border border-cyan-500/30 bg-slate-900 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-400"
                />
                <button type="submit" className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950">
                  Send
                </button>
              </form>
            </div>
          </motion.div>
        )}

        {store.activeView === "agents" && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {store.agents.map((a) => (
              <div key={a.name} className="rounded-xl border border-cyan-500/30 bg-slate-950/70 p-4">
                <h3 className="text-sm font-semibold text-cyan-300">{a.title}</h3>
                <p className="mt-1 text-xs text-slate-400">{a.description}</p>
                <div className="mt-3 text-[11px] text-slate-300">Tools: {a.allowed_tools.join(", ")}</div>
              </div>
            ))}
          </div>
        )}

        {store.activeView === "tasks" && (
          <div className="rounded-xl border border-cyan-500/30 bg-slate-950/70 p-4">
            <h2 className="mb-3 text-sm font-semibold text-cyan-300">Task Manager</h2>
            <div className="mb-4 flex gap-2">
              <input
                value={taskInput}
                onChange={(e) => setTaskInput(e.target.value)}
                placeholder="New task title..."
                className="flex-1 rounded-lg border border-cyan-500/30 bg-slate-900 px-3 py-2 text-xs"
              />
              <button
                onClick={async () => {
                  if (taskInput.trim()) {
                    await store.createTask(taskInput.trim());
                    setTaskInput("");
                  }
                }}
                className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
              >
                Add Task
              </button>
            </div>
            <div className="space-y-2">
              {store.tasks.map((t) => (
                <div key={t.id} className="flex items-center justify-between rounded-lg bg-slate-900/70 px-3 py-2 text-xs">
                  <span>{t.title} ({t.status})</span>
                  {t.status !== "completed" && (
                    <button onClick={() => store.completeTask(t.id)} className="text-cyan-400 hover:underline">
                      Complete
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {store.activeView === "memory" && (
          <div className="rounded-xl border border-cyan-500/30 bg-slate-950/70 p-4">
            <h2 className="mb-3 text-sm font-semibold text-cyan-300">3-Tier Memory Manager</h2>
            <div className="mb-4 flex gap-2">
              <input
                value={memInput}
                onChange={(e) => setMemInput(e.target.value)}
                placeholder="Store a verified long-term memory..."
                className="flex-1 rounded-lg border border-cyan-500/30 bg-slate-900 px-3 py-2 text-xs"
              />
              <button
                onClick={async () => {
                  if (memInput.trim()) {
                    await store.addMemory("long_term", memInput.trim());
                    setMemInput("");
                  }
                }}
                className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
              >
                Save Memory
              </button>
            </div>
            <div className="space-y-2">
              {store.memories.map((m) => (
                <div key={m.id} className="rounded-lg bg-slate-900/70 p-3 text-xs">
                  <span className="mr-2 rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] text-cyan-300">{m.tier}</span>
                  <span className="mr-2 rounded bg-blue-500/20 px-1.5 py-0.5 text-[10px] text-blue-300">{m.source_type}</span>
                  {m.content}
                </div>
              ))}
            </div>
          </div>
        )}

        {store.activeView === "integrations" && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {store.integrations.map((i) => (
              <div key={i.provider} className="rounded-xl border border-cyan-500/30 bg-slate-950/70 p-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-cyan-300">{i.name}</h3>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-amber-300">{i.status}</span>
                </div>
                <p className="mt-2 text-xs text-slate-400">Required env: {i.required_env.join(", ")}</p>
              </div>
            ))}
          </div>
        )}

        {!["dashboard", "agents", "tasks", "memory", "integrations"].includes(store.activeView) && (
          <div className="rounded-xl border border-cyan-500/30 bg-slate-950/70 p-6">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">{store.activeView}</h2>
            <p className="mt-2 text-xs text-slate-400">
              Connected to backend telemetry. Recent audit events: {store.auditLogs.length}. Available LLM providers:{" "}
              {store.systemStatus?.available_llm_providers.join(", ") || "None configured yet (.env)"}.
            </p>
          </div>
        )}
      </main>
    </div>
  );
}
