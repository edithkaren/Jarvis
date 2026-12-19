"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  Bot,
  Brain,
  CheckSquare,
  Cpu,
  Database,
  Globe,
  Laptop,
  MessageSquare,
  Mic,
  Plug,
  Radio,
  Search,
  Settings,
  ShieldAlert,
  Wifi,
  WifiOff,
  Workflow,
} from "lucide-react";
import { JarvisCore3D } from "D:\TR Studio\jarvis-ai\frontend\src\components\core\JarvisCore3D.tsx";
import { LaptopBridgePanel } from "D:\TR Studio\jarvis-ai\frontend\src\components\hud\LaptopBridgePanel.tsx";
import { LiveTasksPanel } from "D:\TR Studio\jarvis-ai\frontend\src\components\hud\LiveTasksPanel.tsx";
import { VoicePanel } from "D:\TR Studio\jarvis-ai\frontend\src\components\voice\VoicePanel.tsx";
import { jarvisFetch } from "D:\TR Studio\jarvis-ai\frontend\src\lib\api.ts";
import { useJarvisStore } from "D:\TR Studio\jarvis-ai\frontend\src\store\useJarvisStore.ts";
import type { JarvisView } from "D:\TR Studio\jarvis-ai\frontend\src\types\jarvis.ts";


const NAV_ITEMS: { id: JarvisView; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "dashboard", label: "Command HUD", icon: Activity },
  { id: "tasks", label: "Live Tasks", icon: CheckSquare },
  { id: "laptop", label: "Laptop Bridge", icon: Laptop },
  { id: "voice", label: "Voice Link", icon: Mic },
  { id: "chat", label: "AI Console", icon: MessageSquare },
  { id: "agents", label: "Agent Matrix", icon: Bot },
  { id: "automation", label: "Automation", icon: Workflow },
  { id: "research", label: "Research Lab", icon: Globe },
  { id: "knowledge", label: "Knowledge Base", icon: Database },
  { id: "integrations", label: "Integrations", icon: Plug },
  { id: "memory", label: "Memory Core", icon: Brain },
  { id: "settings", label: "System & Audit", icon: Settings },
];

export default function JarvisHome() {
  const store = useJarvisStore();
  const [input, setInput] = useState("");
  const [selectedAgent, setSelectedAgent] = useState<string>("");
  const [memInput, setMemInput] = useState("");
  const [researchQuery, setResearchQuery] = useState("");
  const [researchOutput, setResearchOutput] = useState<string | null>(null);
  const [clock, setClock] = useState<string>("");

  useEffect(() => {
    void store.bootstrapSession();
    const updateClock = () => setClock(new Date().toLocaleTimeString());
    updateClock();
    const timer = setInterval(updateClock, 1000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const text = input.trim();
    setInput("");
    if (selectedAgent) {
      await store.sendChat(text, selectedAgent);
    } else {
      await store.sendVoiceCommand(text);
    }
  };

  const handleResearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!researchQuery.trim() || !store.token) return;
    setResearchOutput("Querying Research Agent...");
    try {
      const res = await jarvisFetch<{ status: string; output?: { response?: string }; error?: string }>(
        "/api/research",
        { method: "POST", body: JSON.stringify({ query: researchQuery.trim() }) },
        store.token
      );
      setResearchOutput(res.output?.response || res.error || `Status: ${res.status}`);
    } catch (err) {
      setResearchOutput(err instanceof Error ? err.message : "Research request failed");
    }
  };

  const activeTaskCount = store.tasks.filter((t) => t.status === "pending" || t.status === "in_progress").length;

  return (
    <div className="jarvis-hud-bg flex min-h-screen flex-col lg:flex-row">
      {/* Tactical Left Sidebar */}
      <aside className="flex w-full flex-col border-b border-cyan-500/20 bg-slate-950/85 p-4 backdrop-blur-xl lg:w-64 lg:border-b-0 lg:border-r">
        <div className="mb-5 flex items-center gap-3 border-b border-cyan-500/20 pb-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-400/50 bg-cyan-500/15 shadow-[0_0_16px_rgba(6,182,212,0.25)]">
            <Cpu className="h-5 w-5 text-cyan-300" />
          </div>
          <div>
            <h1 className="font-mono text-sm font-bold tracking-[0.22em] text-cyan-300">J.A.R.V.I.S.</h1>
            <p className="font-mono text-[10px] text-slate-400">
              {store.systemStatus ? `v${store.systemStatus.version} :: ${store.systemStatus.status.toUpperCase()}` : "LINKING BACKEND..."}
            </p>
          </div>
        </div>

        <nav className="grid grid-cols-2 gap-1 sm:grid-cols-3 lg:grid-cols-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = store.activeView === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => store.setActiveView(item.id)}
                className={`flex items-center justify-between rounded-lg px-3 py-2 text-xs font-medium transition ${
                  active
                    ? "border border-cyan-400/50 bg-cyan-500/15 text-cyan-200 shadow-[0_0_12px_rgba(6,182,212,0.14)]"
                    : "border border-transparent text-slate-400 hover:bg-slate-900/90 hover:text-slate-200"
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4" />
                  {item.label}
                </span>
                {item.id === "tasks" && activeTaskCount > 0 && (
                  <span className="rounded-full bg-cyan-500/20 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                    {activeTaskCount}
                  </span>
                )}
                {item.id === "laptop" && store.laptopState?.connected && (
                  <span className="h-2 w-2 rounded-full bg-emerald-400" />
                )}
              </button>
            );
          })}
        </nav>

        <div className="mt-auto pt-5">
          <button
            type="button"
            onClick={() => void store.toggleEmergencyStop()}
            className={`flex w-full items-center justify-center gap-2 rounded-lg border px-3 py-2.5 font-mono text-xs font-bold uppercase tracking-wider transition ${
              store.systemStatus?.emergency_stop
                ? "border-emerald-500/50 bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30"
                : "border-red-500/50 bg-red-500/20 text-red-300 hover:bg-red-500/30"
            }`}
          >
            <ShieldAlert className="h-4 w-4" />
            {store.systemStatus?.emergency_stop ? "Resume System" : "Emergency Stop"}
          </button>
        </div>
      </aside>

      {/* Main HUD Workspace */}
      <div className="flex flex-1 flex-col">
        {/* Top Telemetry Status Header */}
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-cyan-500/20 bg-slate-950/60 px-6 py-3 backdrop-blur-md">
          <div className="flex flex-wrap items-center gap-3 font-mono text-[11px]">
            <span className="flex items-center gap-1.5 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-cyan-200">
              {store.wsStatus === "live" ? <Wifi className="h-3.5 w-3.5 text-emerald-400" /> : <WifiOff className="h-3.5 w-3.5 text-amber-400" />}
              TELEMETRY: {store.wsStatus.toUpperCase()}
            </span>
            <span className="flex items-center gap-1.5 rounded-full border border-cyan-500/25 bg-slate-900/80 px-2.5 py-1 text-slate-300">
              <Laptop className="h-3.5 w-3.5 text-cyan-400" />
              {store.laptopState?.telemetry
                ? `${store.laptopState.telemetry.hostname} • CPU ${store.laptopState.telemetry.cpu_percent ?? "—"}%`
                : "LAPTOP BRIDGE STANDBY"}
            </span>
            <span className="hidden items-center gap-1.5 rounded-full border border-cyan-500/25 bg-slate-900/80 px-2.5 py-1 text-slate-300 sm:flex">
              <Radio className="h-3.5 w-3.5 text-sky-400" />
              LLM: {store.systemStatus?.available_llm_providers.length ? store.systemStatus.available_llm_providers.join(", ").toUpperCase() : "VOICE & LOCAL READY"}
            </span>
          </div>

          <div className="flex items-center gap-3 font-mono text-xs text-cyan-300">
            <span>{clock || "--:--:--"}</span>
          </div>
        </header>

        <main className="flex-1 p-5 lg:p-6">
          {/* Error Banner */}
          {store.errorBanner && (
            <div className="mb-4 flex items-center justify-between rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
              <span>{store.errorBanner}</span>
              <button
                type="button"
                onClick={() => void store.bootstrapSession()}
                className="rounded border border-amber-400/40 px-2 py-0.5 font-mono text-[10px] uppercase hover:bg-amber-500/20"
              >
                Retry Link
              </button>
            </div>
          )}

          {/* Confirmation Gate Banner for Laptop Actions */}
          {store.pendingLaptopAction && (
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-cyan-400/60 bg-cyan-950/60 px-4 py-3 text-xs text-cyan-100 shadow-[0_0_24px_rgba(34,211,238,0.18)]">
              <div className="flex items-center gap-2.5">
                <AlertTriangle className="h-4 w-4 text-amber-300" />
                <span>{store.pendingLaptopAction.message}</span>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => void store.confirmPendingLaptopAction()}
                  className="rounded-lg bg-cyan-400 px-3 py-1.5 font-semibold text-slate-950 hover:bg-cyan-300"
                >
                  Approve &amp; Execute
                </button>
                <button
                  type="button"
                  onClick={store.cancelPendingLaptopAction}
                  className="rounded-lg border border-slate-600 bg-slate-900 px-3 py-1.5 text-slate-300 hover:bg-slate-800"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}

          {/* DASHBOARD HUD */}
          {store.activeView === "dashboard" && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="grid grid-cols-1 gap-5 xl:grid-cols-12">
              {/* Left Column: 3D Core + Voice Console + Compact Laptop Telemetry */}
              <div className="space-y-4 xl:col-span-5">
                <div className="hud-panel rounded-xl p-4">
                  <JarvisCore3D mode={store.coreMode} />
                  <div className="mt-3">
                    <VoicePanel />
                  </div>
                </div>
                <LaptopBridgePanel compact />
              </div>

              {/* Right Column: Command Console + Compact Live Task Queue */}
              <div className="space-y-4 xl:col-span-7">
                <div className="hud-panel flex flex-col rounded-xl p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <h2 className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                      Command &amp; Live Agent Stream
                    </h2>
                    <select
                      value={selectedAgent}
                      onChange={(e) => setSelectedAgent(e.target.value)}
                      className="rounded-lg border border-cyan-500/30 bg-slate-900/90 px-2.5 py-1 text-[11px] text-cyan-200 outline-none"
                    >
                      <option value="">Auto-Route (Voice + AI)</option>
                      {store.agents.map((a) => (
                        <option key={a.name} value={a.name}>
                          {a.title}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="max-h-[300px] min-h-[220px] flex-1 space-y-2.5 overflow-y-auto rounded-lg border border-cyan-500/15 bg-slate-900/65 p-3">
                    {store.messages.length === 0 && (
                      <div className="space-y-2 text-xs text-slate-400">
                        <p className="text-cyan-200/90">
                          JARVIS Tactical HUD initialized. Speak a voice command or type below:
                        </p>
                        <ul className="list-disc space-y-1 pl-4 text-[11px] text-slate-400">
                          <li>&ldquo;Create task deploy API monitoring&rdquo; — adds directly to Live Tasks</li>
                          <li>&ldquo;Laptop status&rdquo; — reads CPU, RAM, disk &amp; battery telemetry</li>
                          <li>&ldquo;Open calculator&rdquo; or &ldquo;Open https://github.com&rdquo; — confirmation-gated laptop action</li>
                          <li>General AI questions automatically route to configured LLM providers in <code>.env</code></li>
                        </ul>
                      </div>
                    )}
                    {store.messages.map((m) => (
                      <div
                        key={m.id}
                        className={`rounded-lg border p-3 text-xs ${
                          m.role === "user"
                            ? "ml-10 border-cyan-500/30 bg-cyan-500/15 text-cyan-100"
                            : "mr-10 border-slate-700/70 bg-slate-800/80 text-slate-200"
                        }`}
                      >
                        <div className="mb-1 font-mono text-[10px] uppercase tracking-wider text-cyan-400/80">
                          {m.role} {m.agent_name ? `:: ${m.agent_name}` : ""} {m.model ? `(${m.model})` : ""}
                        </div>
                        <div className="whitespace-pre-wrap">{m.content}</div>
                      </div>
                    ))}
                  </div>

                  <form onSubmit={handleSend} className="mt-3 flex gap-2">
                    <input
                      value={input}
                      onChange={(e) => setInput(e.target.value)}
                      placeholder="Command JARVIS (e.g. 'create task ...', 'laptop status', 'open notepad', or ask anything)..."
                      className="flex-1 rounded-lg border border-cyan-500/30 bg-slate-900/90 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-400"
                    />
                    <button
                      type="submit"
                      className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 transition hover:bg-cyan-400"
                    >
                      Send
                    </button>
                  </form>
                </div>

                <LiveTasksPanel compact />
              </div>
            </motion.div>
          )}

          {/* DEDICATED LIVE TASKS VIEW */}
          {store.activeView === "tasks" && <LiveTasksPanel />}

          {/* DEDICATED LAPTOP BRIDGE VIEW */}
          {store.activeView === "laptop" && <LaptopBridgePanel />}

          {/* DEDICATED VOICE LINK VIEW */}
          {store.activeView === "voice" && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              <div className="hud-panel rounded-xl p-5">
                <JarvisCore3D mode={store.coreMode} />
                <div className="mt-4">
                  <VoicePanel />
                </div>
              </div>
              <div className="hud-panel rounded-xl p-5">
                <h2 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                  Supported Live Voice Protocols
                </h2>
                <div className="space-y-2.5 text-xs text-slate-300">
                  <div className="rounded-lg border border-cyan-500/20 bg-slate-900/70 p-3">
                    <div className="font-mono text-[11px] text-cyan-300">TASK AUTOMATION</div>
                    <p className="mt-1 text-slate-400">&ldquo;Create task review security logs&rdquo; • &ldquo;Complete task security logs&rdquo; • &ldquo;List tasks&rdquo;</p>
                  </div>
                  <div className="rounded-lg border border-cyan-500/20 bg-slate-900/70 p-3">
                    <div className="font-mono text-[11px] text-cyan-300">LAPTOP TELEMETRY &amp; CONTROL</div>
                    <p className="mt-1 text-slate-400">&ldquo;Laptop status&rdquo; • &ldquo;Check battery&rdquo; • &ldquo;Open notepad&rdquo; • &ldquo;Open calculator&rdquo; • &ldquo;Open https://...&rdquo;</p>
                  </div>
                  <div className="rounded-lg border border-cyan-500/20 bg-slate-900/70 p-3">
                    <div className="font-mono text-[11px] text-cyan-300">MEMORY &amp; HUD NAVIGATION</div>
                    <p className="mt-1 text-slate-400">&ldquo;Remember that I prefer concise briefings&rdquo; • &ldquo;Show tasks&rdquo; • &ldquo;Open laptop&rdquo; • &ldquo;Emergency stop&rdquo;</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* DEDICATED AI CONSOLE VIEW */}
          {store.activeView === "chat" && (
            <div className="hud-panel flex flex-col rounded-xl p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                  Full-Screen Neural Console
                </h2>
                <select
                  value={selectedAgent}
                  onChange={(e) => setSelectedAgent(e.target.value)}
                  className="rounded-lg border border-cyan-500/30 bg-slate-900 px-3 py-1.5 text-xs text-cyan-200"
                >
                  <option value="">Auto-Route (Voice + AI)</option>
                  {store.agents.map((a) => (
                    <option key={a.name} value={a.name}>
                      {a.title}
                    </option>
                  ))}
                </select>
              </div>
              <div className="h-[460px] space-y-3 overflow-y-auto rounded-lg border border-cyan-500/15 bg-slate-900/70 p-4">
                {store.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-lg border p-3 text-xs ${
                      m.role === "user"
                        ? "ml-12 border-cyan-500/30 bg-cyan-500/15 text-cyan-100"
                        : "mr-12 border-slate-700 bg-slate-800/80 text-slate-200"
                    }`}
                  >
                    <div className="mb-1 font-mono text-[10px] uppercase text-cyan-400">
                      {m.role} {m.agent_name ? `:: ${m.agent_name}` : ""} {m.model ? `(${m.model})` : ""}
                    </div>
                    <div className="whitespace-pre-wrap">{m.content}</div>
                  </div>
                ))}
              </div>
              <form onSubmit={handleSend} className="mt-3 flex gap-2">
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Enter command or conversation prompt..."
                  className="flex-1 rounded-lg border border-cyan-500/30 bg-slate-900 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-400"
                />
                <button type="submit" className="rounded-lg bg-cyan-500 px-5 py-2 text-xs font-semibold text-slate-950">
                  Send
                </button>
              </form>
            </div>
          )}

          {/* AGENT MATRIX */}
          {store.activeView === "agents" && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {store.agents.map((a) => (
                <div key={a.name} className="hud-panel rounded-xl p-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-mono text-xs font-semibold uppercase tracking-wider text-cyan-300">{a.title}</h3>
                    <span className="rounded bg-cyan-500/15 px-2 py-0.5 font-mono text-[10px] text-cyan-200">{a.name}</span>
                  </div>
                  <p className="mt-2 text-xs text-slate-400">{a.description}</p>
                  <div className="mt-3 font-mono text-[10px] text-slate-300">Tools: {a.allowed_tools.join(", ")}</div>
                  {a.sensitive_actions.length > 0 && (
                    <div className="mt-1 font-mono text-[10px] text-amber-300/90">
                      Approval required: {a.sensitive_actions.join(", ")}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* MEMORY & KNOWLEDGE BASE */}
          {(store.activeView === "memory" || store.activeView === "knowledge") && (
            <div className="hud-panel rounded-xl p-4">
              <h2 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                {store.activeView === "knowledge" ? "Knowledge Base Memory Tier" : "3-Tier Memory Core"}
              </h2>
              <div className="mb-4 flex gap-2">
                <input
                  value={memInput}
                  onChange={(e) => setMemInput(e.target.value)}
                  placeholder={
                    store.activeView === "knowledge" ? "Store verified knowledge fact..." : "Store a verified long-term memory..."
                  }
                  className="flex-1 rounded-lg border border-cyan-500/30 bg-slate-900 px-3 py-2 text-xs text-slate-100 outline-none"
                />
                <button
                  type="button"
                  onClick={async () => {
                    if (memInput.trim()) {
                      await store.addMemory(store.activeView === "knowledge" ? "knowledge" : "long_term", memInput.trim());
                      setMemInput("");
                    }
                  }}
                  className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
                >
                  Save
                </button>
              </div>
              <div className="space-y-2">
                {store.memories
                  .filter((m) => (store.activeView === "knowledge" ? m.tier === "knowledge" : true))
                  .map((m) => (
                    <div key={m.id} className="rounded-lg border border-cyan-500/15 bg-slate-900/75 p-3 text-xs">
                      <span className="mr-2 rounded bg-cyan-500/20 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">{m.tier}</span>
                      <span className="mr-2 rounded bg-blue-500/20 px-1.5 py-0.5 font-mono text-[10px] text-blue-300">{m.source_type}</span>
                      {m.content}
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* RESEARCH LAB */}
          {store.activeView === "research" && (
            <div className="hud-panel rounded-xl p-5">
              <h2 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                Autonomous Research Lab
              </h2>
              <form onSubmit={handleResearch} className="flex gap-2">
                <input
                  value={researchQuery}
                  onChange={(e) => setResearchQuery(e.target.value)}
                  placeholder="Enter research topic or technical query..."
                  className="flex-1 rounded-lg border border-cyan-500/30 bg-slate-900 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-400"
                />
                <button
                  type="submit"
                  className="flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
                >
                  <Search className="h-3.5 w-3.5" /> Investigate
                </button>
              </form>
              {researchOutput && (
                <div className="mt-4 whitespace-pre-wrap rounded-lg border border-cyan-500/20 bg-slate-900/75 p-4 text-xs text-slate-200">
                  {researchOutput}
                </div>
              )}
            </div>
          )}

          {/* INTEGRATIONS */}
          {store.activeView === "integrations" && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {store.integrations.map((i) => (
                <div key={i.provider} className="hud-panel rounded-xl p-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-mono text-xs font-semibold uppercase tracking-wider text-cyan-300">{i.name}</h3>
                    <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[10px] uppercase text-amber-300">{i.status}</span>
                  </div>
                  <p className="mt-2 font-mono text-[11px] text-slate-400">Required env: {i.required_env.join(", ")}</p>
                </div>
              ))}
            </div>
          )}

          {/* AUTOMATION & SETTINGS */}
          {(store.activeView === "automation" || store.activeView === "settings") && (
            <div className="space-y-4">
              <div className="hud-panel rounded-xl p-5">
                <h2 className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                  {store.activeView === "automation" ? "Automation & Workflow Telemetry" : "System Readiness & Audit Stream"}
                </h2>
                <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
                  {Object.entries(store.systemStatus?.readiness || {}).map(([key, ready]) => (
                    <div key={key} className="rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 font-mono text-[11px]">
                      <div className="text-slate-400">{key}</div>
                      <div className={ready ? "text-emerald-300" : "text-amber-300/80"}>
                        {ready ? "CONFIGURED" : "UNSET (.env)"}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="hud-panel rounded-xl p-5">
                <h3 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                  Security &amp; Action Audit Log ({store.auditLogs.length})
                </h3>
                <div className="max-h-[300px] space-y-1.5 overflow-y-auto">
                  {store.auditLogs.map((log) => (
                    <div
                      key={log.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-900/75 px-3 py-2 font-mono text-[11px]"
                    >
                      <span className="text-cyan-300">
                        {log.event_type} :: {log.actor} → {log.action}
                      </span>
                      <span className="text-slate-400">
                        {log.status} • {new Date(log.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
