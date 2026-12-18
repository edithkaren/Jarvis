from urllib.parse import urlencode
from app.core.config import settings
from app.db.database import _get_conn, _lock

INTEGRATION_CATALOG = [
    {
        "provider": "google",
        "name": "Google Workspace (Gmail, Calendar, Drive, Docs, Sheets)",
        "auth_type": "oauth2",
        "scopes": [
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.compose",
            "https://www.googleapis.com/auth/calendar",
            "https://www.googleapis.com/auth/drive.readonly",
        ],
        "required_env": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"],
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
    },
    {
        "provider": "microsoft",
        "name": "Microsoft 365 (Outlook, OneDrive, Calendar)",
        "auth_type": "oauth2",
        "scopes": ["User.Read", "Mail.Read", "Calendars.ReadWrite", "Files.Read"],
        "required_env": ["MICROSOFT_CLIENT_ID", "MICROSOFT_CLIENT_SECRET"],
        "auth_url": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
    },
    {
        "provider": "github",
        "name": "GitHub (Repositories, Issues, Actions)",
        "auth_type": "oauth2",
        "scopes": ["repo", "read:user"],
        "required_env": ["GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET"],
        "auth_url": "https://github.com/login/oauth/authorize",
    },
    {
        "provider": "notion",
        "name": "Notion Workspace",
        "auth_type": "oauth2",
        "scopes": ["read_content", "update_content"],
        "required_env": ["NOTION_CLIENT_ID"],
        "auth_url": "https://api.notion.com/v1/oauth/authorize",
    },
    {
        "provider": "slack",
        "name": "Slack",
        "auth_type": "oauth2",
        "scopes": ["channels:read", "chat:write"],
        "required_env": ["SLACK_CLIENT_ID"],
        "auth_url": "https://slack.com/oauth/v2/authorize",
    },
    {
        "provider": "n8n",
        "name": "n8n Workflow Automation",
        "auth_type": "api_key",
        "scopes": ["workflows:execute", "webhooks"],
        "required_env": ["N8N_BASE_URL"],
        "auth_url": None,
    },
    {
        "provider": "tavily",
        "name": "Tavily Internet Research API",
        "auth_type": "api_key",
        "scopes": ["web:search"],
        "required_env": ["TAVILY_API_KEY"],
        "auth_url": None,
    },
]


def list_integrations_status(user_id: str) -> list[dict]:
    readiness = settings.provider_readiness()
    with _lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT provider, status, updated_at FROM integration_connections WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        finally:
            conn.close()
    connected_map = {r["provider"]: dict(r) for r in rows}

    results = []
    for item in INTEGRATION_CATALOG:
        prov = item["provider"]
        is_configured = (
            readiness.get(f"{prov}_oauth", False)
            or readiness.get(prov, False)
            or (prov == "tavily" and readiness.get("tavily_search", False))
        )
        conn_info = connected_map.get(prov)
        if conn_info and conn_info["status"] == "connected":
            status = "connected"
        elif is_configured:
            status = "ready_for_auth"
        else:
            status = "configuration_required"

        results.append({
            "provider": prov,
            "name": item["name"],
            "auth_type": item["auth_type"],
            "status": status,
            "scopes": item["scopes"],
            "required_env": item["required_env"],
            "updated_at": conn_info["updated_at"] if conn_info else None,
        })
    return results


def build_oauth_authorize_url(provider: str, redirect_uri: str, state: str) -> dict:
    item = next((i for i in INTEGRATION_CATALOG if i["provider"] == provider), None)
    if not item or item["auth_type"] != "oauth2":
        raise ValueError(f"Provider '{provider}' does not support OAuth 2.0.")

    client_id_map = {
        "google": settings.google_client_id,
        "microsoft": settings.microsoft_client_id,
        "github": settings.github_client_id,
        "notion": settings.notion_client_id,
        "slack": settings.slack_client_id,
    }
    client_id = client_id_map.get(provider, "")
    if not client_id:
        return {
            "status": "configuration_required",
            "provider": provider,
            "required_env": item["required_env"],
            "message": f"Set {', '.join(item['required_env'])} in backend .env to enable {item['name']} OAuth.",
        }

    params = urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(item["scopes"]),
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
    })
    return {"status": "ready", "provider": provider, "authorize_url": f"{item['auth_url']}?{params}"}
