from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import core_routes, feature_routes
from app.core.config import settings
from app.db.database import init_db, is_emergency_stopped


class ConnectionManager:
    def __init__(self) -> None:
        self.active: dict[str, list[WebSocket]] = {}

    async def connect(self, user_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self.active.setdefault(user_id, []).append(ws)

    def disconnect(self, user_id: str, ws: WebSocket) -> None:
        if user_id in self.active and ws in self.active[user_id]:
            self.active[user_id].remove(ws)

    async def broadcast(self, user_id: str, payload: dict) -> None:
        for ws in list(self.active.get(user_id, [])):
            await ws.send_json(payload)


ws_manager = ConnectionManager()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(core_routes.router)
app.include_router(feature_routes.router)


@app.websocket("/ws/{user_id}")
async def websocket_endpoint(ws: WebSocket, user_id: str):
    await ws_manager.connect(user_id, ws)
    await ws.send_json({"type": "telemetry", "emergency_stop": is_emergency_stopped(), "status": "connected"})
    try:
        while True:
            data = await ws.receive_json()
            if data.get("type") == "ping":
                await ws.send_json({"type": "pong", "emergency_stop": is_emergency_stopped()})
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, ws)
