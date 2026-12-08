from contextlib import closing

import pytest

from learning_agent.engine import LearningEngine
from learning_agent.models import ErrorItem, Topic, TopicStatus
from learning_agent.store import Store


def test_error_archives_after_two_consecutive_passes():
    store = Store(":memory:")
    engine = LearningEngine(store)
    topic = Topic("Spring", quiz_keywords=["proxy"])
    engine.push(topic)
    engine.grade_quiz(topic, "rollback", correct_note="Use a proxy")

    for passed, streak in [(True, 1), (False, 0), (True, 1)]:
        engine.review_error(topic.name, passed)
        assert [error.streak_correct for error in store.errors()] == [streak]
        assert engine.daily_plan()["error_reviews"] == [topic.name]

    engine.review_error(topic.name, True)

    assert store.errors() == []
    assert engine.daily_plan()["error_reviews"] == []
    assert store.errors(include_archived=True) == [
        ErrorItem(topic.name, topic.misconception, "Use a proxy", 2, True)
    ]
    assert engine.pending_queue()[0].status == TopicStatus.NEEDS_RETRY

    engine.review_error(topic.name, False)
    assert store.errors(include_archived=True)[0].streak_correct == 2


def test_duplicate_sources_advance_independently_and_persist(tmp_path):
    db_path = tmp_path / "reviews.db"
    store = Store(db_path)
    with closing(store.conn):
        engine = LearningEngine(store)
        store.add_error(ErrorItem("Spring", "already mastered", "note"))
        engine.review_error("Spring", True)
        engine.review_error("Spring", True)
        store.add_error(ErrorItem("Spring", "one previous pass", "note"))
        engine.review_error("Spring", True)
        store.add_error(ErrorItem("Spring", "new error", "note"))
        store.add_error(ErrorItem("spring", "different source", "note"))

        engine.review_error("Spring", True)
        engine.review_error("unknown", False)

    reopened = Store(db_path)
    with closing(reopened.conn):
        assert {error.misconception for error in reopened.errors()} == {
            "new error", "different source"
        }
        assert {
            error.misconception: (error.streak_correct, error.archived)
            for error in reopened.errors(include_archived=True)
        } == {
            "already mastered": (2, True),
            "one previous pass": (2, True),
            "new error": (1, False),
            "different source": (0, False),
        }


@pytest.mark.parametrize("status", [TopicStatus.PUSHED_PENDING, TopicStatus.NEEDS_RETRY])
def test_explicit_confirmation_persists_without_reviewing_errors(tmp_path, status):
    db_path = tmp_path / "confirmation.db"
    store = Store(db_path)
    error = ErrorItem("Spring", "wrong principle", "correct principle")
    with closing(store.conn):
        engine = LearningEngine(store)
        topic = Topic("Spring", status)
        store.upsert_topic(topic)
        store.add_error(error)
        engine.push(Topic("JVM"))

        engine.confirm_explicitly(topic)

    reopened = Store(db_path)
    with closing(reopened.conn):
        engine = LearningEngine(reopened)
        assert {topic.name: topic.status for topic in reopened.topics()} == {
            "Spring": TopicStatus.CONFIRMED,
            "JVM": TopicStatus.PUSHED_PENDING,
        }
        remaining, = engine.pending_queue()
        assert remaining.name == "JVM"
        assert engine.next_to_push(["New"]) is None
        assert reopened.errors(include_archived=True) == [error]

        engine.confirm_explicitly(remaining)
        assert engine.next_to_push(["New"]) == "New"
        assert reopened.errors(include_archived=True) == [error]
