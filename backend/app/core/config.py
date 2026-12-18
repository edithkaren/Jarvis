import os
from pathlib import Path
from typing import Dict
from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "JARVIS AI"
    version: str = "1.0.0"
    environment: str = os.getenv("JARVIS_ENV", "development")
    secret_key: str = os.getenv("JARVIS_SECRET_KEY", "dev-only-change-in-production-32bytes!")
    encryption_key: str = os.getenv("JARVIS_ENCRYPTION_KEY", "")
    db_path: str = os.getenv("JARVIS_DB_PATH", str(Path(__file__).resolve().parents[2] / "jarvis_local.db"))
    sandbox_root: str = os.getenv("JARVIS_SANDBOX_ROOT", str(Path(__file__).resolve().parents[2] / "sandbox_files"))
    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")

    # Supabase
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_anon_key: str = os.getenv("SUPABASE_ANON_KEY", "")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    supabase_jwt_secret: str = os.getenv("SUPABASE_JWT_SECRET", "")

    # AI Providers
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    huggingface_api_key: str = os.getenv("HUGGINGFACE_API_KEY", "")

    # Voice
    elevenlabs_api_key: str = os.getenv("ELEVENLABS_API_KEY", "")
    elevenlabs_voice_id: str = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")

    # OAuth & External Integrations
    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "")
    google_client_secret: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    microsoft_client_id: str = os.getenv("MICROSOFT_CLIENT_ID", "")
    microsoft_client_secret: str = os.getenv("MICROSOFT_CLIENT_SECRET", "")
    github_client_id: str = os.getenv("GITHUB_CLIENT_ID", "")
    github_client_secret: str = os.getenv("GITHUB_CLIENT_SECRET", "")
    notion_client_id: str = os.getenv("NOTION_CLIENT_ID", "")
    slack_client_id: str = os.getenv("SLACK_CLIENT_ID", "")
    n8n_base_url: str = os.getenv("N8N_BASE_URL", "")
    n8n_api_key: str = os.getenv("N8N_API_KEY", "")
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    openweather_api_key: str = os.getenv("OPENWEATHER_API_KEY", "")

    def provider_readiness(self) -> Dict[str, bool]:
        return {
            "openai": bool(self.openai_api_key),
            "anthropic": bool(self.anthropic_api_key),
            "gemini": bool(self.gemini_api_key),
            "huggingface": bool(self.huggingface_api_key),
            "elevenlabs": bool(self.elevenlabs_api_key),
            "supabase": bool(self.supabase_url and self.supabase_service_role_key),
            "google_oauth": bool(self.google_client_id and self.google_client_secret),
            "microsoft_oauth": bool(self.microsoft_client_id and self.microsoft_client_secret),
            "github_oauth": bool(self.github_client_id and self.github_client_secret),
            "n8n": bool(self.n8n_base_url),
            "tavily_search": bool(self.tavily_api_key),
        }


settings = Settings()
Path(settings.sandbox_root).mkdir(parents=True, exist_ok=True)
