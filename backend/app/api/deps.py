from fastapi import Header, HTTPException, status
from app.security.crypto import verify_session_token
from app.security.guardrails import check_rate_limit


async def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token. Obtain a session token via POST /api/auth/session.",
        )
    token = authorization.split(" ", 1)[1].strip()
    payload = verify_session_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.")
    user_id = str(payload.get("sub", "owner"))
    if not check_rate_limit(user_id):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded.")
    return {"user_id": user_id, "role": payload.get("role", "user")}
