import json
import uuid
from typing import Any, Optional
from app.db.database import _get_conn, _lock, _utc_now, cosine_similarity, simple_embedding


class MemoryService:
    """3-Tier Memory System: short_term, long_term, and knowledge."""

    def add_memory(
        self,
        user_id: str,
        tier: str,
        content: str,
        summary: Optional[str] = None,
        source_type: str = "verified",
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        mem_id = str(uuid.uuid4())
        now = _utc_now()
        emb = simple_embedding(content)
        with _lock:
            conn = _get_conn()
            try:
                conn.execute(
                    """
                    INSERT INTO memories (id, user_id, tier, content, summary, source_type, metadata, embedding, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        mem_id,
                        user_id,
                        tier,
                        content,
                        summary or content[:160],
                        source_type,
                        json.dumps(metadata or {}),
                        json.dumps(emb),
                        now,
                        now,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        return {
            "id": mem_id,
            "user_id": user_id,
            "tier": tier,
            "content": content,
            "summary": summary or content[:160],
            "source_type": source_type,
            "metadata": metadata or {},
            "created_at": now,
        }

    def list_memories(self, user_id: str, tier: Optional[str] = None, query: Optional[str] = None, limit: int = 20) -> list[dict[str, Any]]:
        with _lock:
            conn = _get_conn()
            try:
                if tier:
                    rows = conn.execute(
                        "SELECT * FROM memories WHERE user_id = ? AND tier = ? ORDER BY updated_at DESC",
                        (user_id, tier),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM memories WHERE user_id = ? ORDER BY updated_at DESC",
                        (user_id,),
                    ).fetchall()
            finally:
                conn.close()

        items = []
        q_emb = simple_embedding(query) if query else None
        for r in rows:
            emb = json.loads(r["embedding"] or "[]")
            score = cosine_similarity(q_emb, emb) if q_emb else 1.0
            if query and query.lower() in r["content"].lower():
                score += 0.5
            items.append({
                "id": r["id"],
                "tier": r["tier"],
                "content": r["content"],
                "summary": r["summary"],
                "source_type": r["source_type"],
                "metadata": json.loads(r["metadata"] or "{}"),
                "score": round(score, 4),
                "created_at": r["created_at"],
            })

        if query:
            items.sort(key=lambda x: x["score"], reverse=True)
        return items[:limit]

    def delete_memory(self, user_id: str, memory_id: str) -> bool:
        with _lock:
            conn = _get_conn()
            try:
                cur = conn.execute("DELETE FROM memories WHERE id = ? AND user_id = ?", (memory_id, user_id))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()


memory_service = MemoryService()
