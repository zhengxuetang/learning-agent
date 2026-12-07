import sys

sys.path.insert(0, "src")

from fastapi.testclient import TestClient
from learning_agent.api import create_app


def _make_client(tmp_path):
    db_file = tmp_path / "test.db"
    app = create_app(db_path=str(db_file))
    return TestClient(app)


def test_api_plan_and_queue_seeded(tmp_path):
    with _make_client(tmp_path) as client:
        plan_resp = client.get("/api/plan")
        assert plan_resp.status_code == 200
        plan = plan_resp.json()
        assert plan["follow_up"] == ["Spring Transaction", "JVM GC"]
        assert plan["new_topic"] is None
        assert plan["coding"] == [
            "Longest Substring Without Repeating Characters",
            "Two Sum",
        ]

        queue_resp = client.get("/api/queue")
        assert queue_resp.status_code == 200
        assert queue_resp.json() == [
            {"name": "Spring Transaction", "status": "needs_retry"},
            {"name": "JVM GC", "status": "pushed_pending"},
        ]


def test_api_dashboard_renders_chinese_status_labels(tmp_path):
    with _make_client(tmp_path) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.text
        assert "待确认队列" in html
        assert "错题本" in html
        assert "手撕台账" in html
        assert "Spring Transaction" in html
        assert "JVM GC" in html
        assert "需重答" in html
        assert "待确认" in html


def test_api_quiz_wrong_then_correct_and_confirm(tmp_path):
    with _make_client(tmp_path) as client:
        wrong = client.post(
            "/api/quiz",
            json={"topic_name": "Spring Transaction", "answer": "会回滚"},
        )
        assert wrong.status_code == 200
        assert wrong.json()["passed"] is False

        ok = client.post(
            "/api/quiz",
            json={
                "topic_name": "Spring Transaction",
                "answer": "不会回滚，因为同类调用没有走代理",
            },
        )
        assert ok.status_code == 200
        assert ok.json() == {"passed": True, "message": "confirmed"}

        confirm = client.post(
            "/api/confirm",
            json={"topic_name": "JVM GC"},
        )
        assert confirm.status_code == 200
        assert confirm.json() == {"topic_name": "JVM GC", "status": "confirmed"}

        assert client.get("/api/queue").json() == []


def test_api_unknown_topic_returns_404(tmp_path):
    with _make_client(tmp_path) as client:
        resp = client.post(
            "/api/quiz",
            json={"topic_name": "NonExistent", "answer": "anything"},
        )
        assert resp.status_code == 404
