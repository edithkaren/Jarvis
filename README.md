# JARVIS AI — Autonomous Multimodal Personal AI Operating System

## Quick Start (Local)
1. Copy `.env.example` to `.env` and add at least one LLM key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`).
2. **Backend**:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
3. **Run Backend Tests**:
   ```bash
   cd backend
   python3 -m unittest tests/test_jarvis_api.py -v
   ```
4. **Frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
5. **Supabase Production DB**: Apply `supabase/migrations/001_initial_schema.sql` in your Supabase SQL Editor.
