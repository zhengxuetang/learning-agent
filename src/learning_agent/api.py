from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .cli import seed as seed_store
from .engine import LearningEngine
from .models import CodingProblem, Topic, TopicStatus
from .store import Store

DEFAULT_DB_PATH = os.getenv("LEARNING_AGENT_DB", "learning_agent.db")
DEFAULT_SEED_PATH = Path(__file__).resolve().parents[2] / "data" / "seed.json"
DASHBOARD_HTML_PATH = Path(__file__).resolve().with_name("dashboard.html")


class QuizRequest(BaseModel):
    topic_name: str
    answer: str


class ConfirmRequest(BaseModel):
    topic_name: str


def _seed_if_empty(store: Store, seed_path: Path) -> None:
    """Initialize SQLite from seed.json only when both topics and problems are empty."""
    if store.topics() or store.problems():
        return
    if seed_path == Path("data/seed.json"):
        seed_store(store)
        return
    if not seed_path.exists():
        return
    data = json.loads(seed_path.read_text(encoding="utf-8"))
    for t in data.get("topics", []):
        store.upsert_topic(
            Topic(
                t["name"],
                TopicStatus(t["status"]),
                t.get("quiz_question", ""),
                t.get("quiz_keywords", []),
            )
        )
    for p in data.get("problems", []):
        store.upsert_problem(CodingProblem(p["id"], p["title"], p["status"]))


def _open_engine(db_path: str) -> tuple[Store, LearningEngine]:
    store = Store(db_path)
    return store, LearningEngine(store)


def _find_topic(store: Store, topic_name: str) -> Topic:
    topic = next((t for t in store.topics() if t.name == topic_name), None)
    if topic is None:
        raise HTTPException(status_code=404, detail=f"Topic '{topic_name}' not found")
    return topic


def create_app(
    db_path: str | None = None,
    seed_path: str | Path | None = None,
) -> FastAPI:
    resolved_db = db_path or os.getenv("LEARNING_AGENT_DB", DEFAULT_DB_PATH)
    resolved_seed = Path(seed_path) if seed_path is not None else DEFAULT_SEED_PATH

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        store = Store(resolved_db)
        try:
            _seed_if_empty(store, resolved_seed)
        finally:
            store.conn.close()
        yield

    application = FastAPI(
        title="Learning Agent API",
        description="Confirmation-gated personal learning agent API & dashboard",
        lifespan=lifespan,
    )

    @application.get("/", response_class=HTMLResponse)
    def dashboard() -> HTMLResponse:
        store, engine = _open_engine(resolved_db)
        try:
            payload = {
                "plan": engine.daily_plan(),
                "queue": [
                    {
                        "name": t.name,
                        "status": t.status.value,
                        "quiz_question": t.quiz_question,
                        "wrong_count": t.wrong_count,
                    }
                    for t in engine.pending_queue()
                ],
                "errors": [
                    {
                        "source": e.source,
                        "misconception": e.misconception,
                        "correct_note": e.correct_note,
                        "streak_correct": e.streak_correct,
                        "archived": e.archived,
                    }
                    for e in store.errors()
                ],
                "problems": [
                    {
                        "leetcode_id": p.leetcode_id,
                        "title": p.title,
                        "status": p.status,
                    }
                    for p in store.problems()
                ],
            }
        finally:
            store.conn.close()

        template = DASHBOARD_HTML_PATH.read_text(encoding="utf-8")
        safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
        return HTMLResponse(template.replace("__INITIAL_DATA_JSON__", safe_json))

    @application.get("/api/plan")
    def get_plan() -> dict:
        store, engine = _open_engine(resolved_db)
        try:
            return engine.daily_plan()
        finally:
            store.conn.close()

    @application.get("/api/queue")
    def get_queue() -> list[dict[str, str]]:
        store, engine = _open_engine(resolved_db)
        try:
            return [
                {"name": t.name, "status": t.status.value}
                for t in engine.pending_queue()
            ]
        finally:
            store.conn.close()

    @application.post("/api/quiz")
    def post_quiz(req: QuizRequest) -> dict[str, bool | str]:
        store, engine = _open_engine(resolved_db)
        try:
            topic = _find_topic(store, req.topic_name)
            passed, message = engine.grade_quiz(topic, req.answer)
            return {"passed": passed, "message": message}
        finally:
            store.conn.close()

    @application.post("/api/confirm")
    def post_confirm(req: ConfirmRequest) -> dict[str, str]:
        store, engine = _open_engine(resolved_db)
        try:
            topic = _find_topic(store, req.topic_name)
            engine.confirm_explicitly(topic)
            return {"topic_name": topic.name, "status": topic.status.value}
        finally:
            store.conn.close()

    return application


app = create_app()
