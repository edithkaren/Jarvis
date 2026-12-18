# JARVIS AI — System Architecture & Engineering Blueprint

## 1. Complete System Architecture
JARVIS AI is a modular, event-driven, multi-agent personal operating system split into four decoupled planes:
1. **Presentation & Voice Plane (Next.js 15+ / React / TypeScript / Three.js / Zustand)**:
   - Renders the futuristic holographic HUD (`JarvisCore3D`), real-time WebSocket stream, voice I/O pipeline (Web Speech API / ElevenLabs TTS + Web Audio API waveform), and 11 operational modules.
   - Zero AI keys or OAuth client secrets are ever exposed to the browser; all requests route through authenticated FastAPI endpoints.
2. **Control & Intelligence Plane (FastAPI / LangGraph-compatible Orchestrator / Celery)**:
   - **Intelligence Engine**: Intent classifier -> Memory retriever -> Model router (OpenAI / Anthropic / Gemini with fallback) -> Agent selector -> Confirmation gate -> Tool executor -> Response synthesizer -> Memory writer.
   - **Multi-Agent Orchestrator**: Coordinates 10 specialized agents, each isolated by explicit Pydantic I/O schemas, tool allowlists, execution logs, and human-in-the-loop (HITL) confirmation gates.
   - **Background Workers**: Celery + Redis handle long-running research, scheduled automations, n8n webhook callbacks, and embedding generation.
3. **Persistence & Vector Memory Plane (Supabase PostgreSQL + pgvector + Redis)**:
   - **Short-Term Memory**: Redis / active session window for current conversation and task state.
   - **Long-Term Memory**: PostgreSQL + `pgvector` (`vector(1536)`) storing user preferences, decisions, projects, and interaction summaries with metadata filtering and confidence tags (`verified`, `retrieved`, `assumption`).
   - **Knowledge Memory**: Chunked uploaded documents, research notes, and project docs indexed with HNSW/IVFFlat vector search.
4. **Security & Integration Plane (OAuth 2.0 / Fernet Vault / Sandbox / Audit)**:
   - Supabase JWT verification + RBAC + PostgreSQL Row-Level Security (RLS).
   - Fernet-encrypted OAuth 2.0 token vault (`integration_tokens`).
   - Global **Emergency Stop** (`system_state.emergency_stop`) checked before every agent step, tool call, and computer-control action.

## 2. Architecture Diagram
```mermaid
flowchart TB
    User["User (Text / Voice / HUD)"] --> FE["Next.js 15+ Frontend (Three.js, Zustand, WebSockets)"]
    FE -->|HTTPS REST + WSS| GW["FastAPI Gateway (Auth, Rate Limit, Prompt Guard)"]
    GW --> Engine["JARVIS Intelligence Engine"]
    Engine --> Router["LLM Router (OpenAI / Claude / Gemini + Fallback)"]
    Engine --> Mem["3-Tier Memory (Redis STM + pgvector LTM/Knowledge)"]
    Engine --> Orch["Multi-Agent Orchestrator"]
    Orch --> Agents["10 Specialized Agents (PA, Research, Coding, Design, Email, Business, Marketing, Automation, Data, Computer Control)"]
    Agents -->|Confirmation Gate| HITL["User Approval / Emergency Stop"]
    Agents --> Integrations["OAuth 2.0 Integrations (Google, Microsoft, GitHub, Notion, Slack, n8n)"]
    Agents --> Sandbox["Restricted Computer & Code Sandbox"]
    GW --> DB["Supabase PostgreSQL + pgvector + Audit Logs"]
    Orch --> Celery["Celery Workers + Redis"]
```

## 3. Database Schema
Implemented in `supabase/migrations/001_initial_schema.sql`:
- `users_profile` (extends `auth.users`): `id`, `display_name`, `role`, `preferences`, `created_at`
- `conversations` & `messages`: session history, model used, token counts, citations
- `memories`: `id`, `user_id`, `tier` (`short_term` | `long_term` | `knowledge`), `content`, `summary`, `source_type` (`verified` | `retrieved` | `assumption`), `metadata` (JSONB), `embedding` (`vector(1536)`), `created_at`, `updated_at`
- `tasks`: `id`, `user_id`, `title`, `description`, `status`, `priority`, `due_at`, `assigned_agent`, `created_at`
- `agent_executions`: `id`, `user_id`, `agent_name`, `intent`, `input_payload`, `output_payload`, `status` (`pending_confirmation` | `running` | `completed` | `failed` | `aborted`), `requires_confirmation`, `error_message`, `duration_ms`, `created_at`
- `integration_connections`: `id`, `user_id`, `provider`, `status`, `scopes`, `encrypted_access_token`, `encrypted_refresh_token`, `expires_at`, `updated_at`
- `automation_workflows`: `id`, `user_id`, `name`, `trigger_type`, `cron_expr`, `n8n_webhook_url`, `is_active`, `last_run_at`
- `audit_logs`: immutable append-only log of auth, tool calls, confirmations, file access, and emergency stops.

## 4. API Specification
| Endpoint | Method(s) | Purpose |
| :--- | :--- | :--- |
| `/api/auth/session` | `GET`, `POST` | Validate Supabase JWT or issue dev session token |
| `/api/chat` | `POST`, `GET` | Send message to Intelligence Engine; list history |
| `/api/voice/synthesize` | `POST` | Proxy TTS via ElevenLabs (or return browser TTS fallback config) |
| `/api/voice/transcribe` | `POST` | Proxy STT via OpenAI Whisper (or report missing key) |
| `/api/agents` | `GET` | List all 10 agents, permissions, and schemas |
| `/api/agents/execute` | `POST` | Execute or confirm/reject a pending agent action |
| `/api/memory` | `GET`, `POST`, `DELETE` | List, search (semantic/text), create, or delete memories |
| `/api/tasks` | `GET`, `POST`, `PATCH`, `DELETE` | Full task & reminder CRUD |
| `/api/automation` | `GET`, `POST`, `PATCH` | Manage n8n/scheduled workflows & trigger runs |
| `/api/research` | `POST` | Dispatch Research Agent web/market query |
| `/api/integrations` | `GET`, `POST`, `DELETE` | Check OAuth/API status, initiate OAuth, disconnect |
| `/api/files` | `GET`, `POST` | Upload & inspect files in sandboxed user directory |
| `/api/system/status` | `GET`, `POST` | Health, provider readiness, toggle global Emergency Stop |
| `/api/audit` | `GET` | Query immutable security & execution audit logs |
| `/ws/{user_id}` | `WebSocket` | Real-time agent telemetry, chat streaming, emergency stop |

## 5. Agent Architecture
Each agent inherits from `BaseAgent` with strict `AgentPermission` boundaries:
- **Personal Assistant (`personal_assistant`)**: Planning, tasks, calendar, reminders.
- **Research (`research`)**: Web search, page extraction, market/competitor synthesis.
- **Coding (`coding`)**: Code generation, debugging, repo analysis, sandboxed test runs.
- **Design (`design`)**: UI/UX specs, component architecture, branding concepts.
- **Email (`email`)**: Gmail read/summarize/draft; **requires confirmation** to send.
- **Business (`business`)**: Strategy, proposals, financial analysis.
- **Marketing (`marketing`)**: Content calendars, SEO, campaign analytics.
- **Automation (`automation`)**: n8n workflows, webhooks, scheduled jobs.
- **Data Analyst (`data_analyst`)**: CSV/Excel/DB parsing, trend & chart specs.
- **Computer Control (`computer_control`)**: Allowlisted app/file/browser actions; **requires confirmation** for every state-changing action.

## 6. Folder Structure
- `jarvis-ai/docs/ARCHITECTURE.md` — Full blueprint
- `jarvis-ai/supabase/migrations/001_initial_schema.sql` — PostgreSQL + pgvector + RLS schema
- `jarvis-ai/backend/` — FastAPI app, engine, 10 agents, security, integrations, tests
- `jarvis-ai/frontend/` — Next.js 15+ App Router, Three.js core, voice UI, Zustand store
- `jarvis-ai/docker-compose.yml` & `.env.example` — Containerized deployment

## 7. Integration Strategy
- **OAuth 2.0**: Google Workspace, Microsoft Graph, GitHub, Notion, Slack use standard OAuth 2.0 Authorization Code flow with PKCE/state validation and Fernet-encrypted token storage.
- **No Simulated Integrations**: When `CLIENT_ID`/`API_KEY` is absent in `.env`, `/api/integrations` returns `status: "configuration_required"` with exact setup instructions and required scopes.

## 8. Security Architecture
- Supabase Auth JWT + RLS (`auth.uid() = user_id`) on all user tables.
- Fernet symmetric encryption (`ENCRYPTION_KEY`) for stored OAuth tokens.
- Prompt injection scanner on external untrusted text (webpages/emails/docs) before passing to tool-calling agents.
- Confirmation gate (`requires_confirmation=True`) for sending emails, deleting files, executing shell/computer commands, publishing posts, or financial/external transactions.
- Global **Emergency Stop** (`POST /api/system/status` with `emergency_stop: true`) immediately halts agent execution.

## 9. Development Roadmap
- **Phase 1 (Foundation)**: Monorepo, DB schema + SQLite local adapter, Auth, Core APIs, Dashboard shell.
- **Phase 2 (AI Intelligence)**: Multi-provider LLM router (OpenAI/Claude/Gemini), intent classifier, 3-tier memory.
- **Phase 3 (Voice)**: Web Speech STT/TTS + Web Audio waveform + ElevenLabs/Whisper backend proxy.
- **Phase 4 (Multi-Agent System)**: Orchestrator, 10 specialized agents, HITL confirmation gates, WebSocket monitor.
- **Phase 5 (Integrations)**: OAuth 2.0 flows, n8n webhook bridge, GitHub/Google/Microsoft connectors.
- **Phase 6 (Computer Control)**: Path-jailed file manager, command allowlist, emergency stop.
- **Phase 7 (Production)**: Automated backend test suite, Docker Compose, environment docs, security audit.
