from pathlib import Path

from learning_agent.cli import seed
from learning_agent.engine import LearningEngine
from learning_agent.models import ErrorItem, Topic, TopicStatus
from learning_agent.push import render_daily_push
from learning_agent.store import Store


class StubEngine:
    def __init__(self, follow_up, queue, new_topic="Candidate Topic"):
        self.plan = {
            "follow_up": follow_up,
            "new_topic": new_topic,
            "error_reviews": [],
            "coding": [],
        }
        self.queue = queue

    def daily_plan(self):
        return self.plan

    def pending_queue(self):
        return self.queue


def test_seeded_digest_shows_follow_ups_and_quizzes_without_writes(monkeypatch):
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    store = Store(":memory:")
    seed(store)
    store.add_error(ErrorItem("Review sentinel", "Misconception", "Correct note"))
    before = list(store.conn.iterdump())
    changes = store.conn.total_changes

    digest = render_daily_push(LearningEngine(store))

    assert "07:00" in digest.splitlines()[0]
    assert digest.index("Spring Transaction") < digest.index("JVM GC")
    assert (
        "A (no annotation) calls this.B() where B is @Transactional and throws "
        "RuntimeException. Will it roll back? Why?"
    ) in digest
    assert "Survivor age threshold to old gen? What about an object too large for Eden?" in digest
    assert "Review sentinel" not in digest
    assert "Longest Substring Without Repeating Characters" not in digest
    assert "Two Sum" not in digest
    assert list(store.conn.iterdump()) == before
    assert store.conn.total_changes == changes


def test_plan_follow_ups_block_new_topic_even_with_empty_live_queue():
    engine = StubEngine(["Second topic", "First topic"], [])

    digest = render_daily_push(engine)

    assert digest.index("Second topic") < digest.index("First topic")
    assert "Candidate Topic" not in digest


def test_live_queue_fallback_blocks_new_topic_and_skips_empty_question():
    engine = StubEngine(
        [],
        [
            Topic("Pending with quiz", TopicStatus.PUSHED_PENDING, "What changed?"),
            Topic("Pending without quiz", TopicStatus.NEEDS_RETRY),
        ],
    )

    digest = render_daily_push(engine)

    assert "Candidate Topic" not in digest
    lines = digest.splitlines()
    assert len(lines) == 4
    assert "Pending with quiz" in lines[1]
    assert "What changed?" in lines[2]
    assert "Pending without quiz" in lines[3]


def test_clear_queue_shows_supplied_new_topic():
    digest = render_daily_push(StubEngine([], []))

    assert "Candidate Topic" in digest


def test_empty_real_plan_shows_empty_state():
    digest = render_daily_push(LearningEngine(Store(":memory:")))

    assert "No topics scheduled." in digest
