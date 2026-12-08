from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

from learning_agent.engine import LearningEngine
from learning_agent.llm_grader import LLMGrader
from learning_agent.models import Topic, TopicStatus
from learning_agent.store import Store


@pytest.mark.parametrize("key", [None, " \t"], ids=["unset", "blank"])
def test_keyword_grading_without_key(monkeypatch, key):
    if key is None:
        monkeypatch.delenv("LLM_API_KEY", raising=False)
    else:
        monkeypatch.setenv("LLM_API_KEY", key)
    grader = LLMGrader()
    request = Mock(side_effect=AssertionError("Unexpected provider call"))
    monkeypatch.setattr(grader, "_request_grade", request)

    for points, answer, expected in [
        (["PROXY", "rollback"], "Proxied? A proxy can trigger ROLLBACK.", True),
        (["proxy", "rollback"], "A proxy.", False),
        ([], "", True),
    ]:
        passed, message = grader.grade("How does it work?", points, answer)
        assert passed is expected
        assert message
    request.assert_not_called()


@pytest.mark.parametrize(
    "answer, payload, expected",
    [
        ("An intermediary handles the request.", '{"passed": true, "message": "Accepted"}', (True, "Accepted")),
        ("proxy", '{"passed": false, "message": "Explain why"}', (False, "Explain why")),
    ],
    ids=["semantic-pass", "explicit-failure"],
)
def test_provider_verdict_overrides_keywords(monkeypatch, answer, payload, expected):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    grader = LLMGrader()
    monkeypatch.setattr(grader, "_request_grade", Mock(return_value=payload))

    assert grader.grade("What handles the request?", ["proxy"], answer) == expected


@pytest.mark.parametrize(
    "response",
    [
        TimeoutError(),
        HTTPError("https://example.invalid", 503, "Unavailable", {}, None),
        "invalid JSON",
        '{"passed": "false", "message": "Invalid verdict"}',
        '{"passed": false}',
        '{"passed": false, "message": 42}',
        "[]",
    ],
    ids=["timeout", "http", "json", "verdict-type", "missing-field", "message-type", "shape"],
)
def test_provider_failure_falls_back_to_keywords(monkeypatch, response):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    grader = LLMGrader()
    request = Mock(side_effect=response) if isinstance(response, Exception) else Mock(return_value=response)
    monkeypatch.setattr(grader, "_request_grade", request)

    passed, message = grader.grade("What handles the request?", ["proxy"], "A PROXY.")
    assert passed is True
    assert "fallback" in message.lower()
    passed, message = grader.grade("What handles the request?", ["proxy"], "An intermediary.")
    assert passed is False
    assert "fallback" in message.lower()


def test_engine_persists_injected_pass():
    store = Store(":memory:")
    grader = Mock()
    grader.grade.return_value = (True, "Accepted")
    engine = LearningEngine(store, grader=grader)
    topic = Topic("Spring", quiz_question="How does it work?", quiz_keywords=["proxy"], wrong_count=1)
    engine.push(topic)

    assert engine.grade_quiz(topic, "An intermediary.") == (True, "Accepted")
    grader.grade.assert_called_once_with("How does it work?", ["proxy"], "An intermediary.")
    persisted, = store.topics()
    assert persisted.status == TopicStatus.CONFIRMED
    assert persisted.wrong_count == 1
    assert store.errors() == []


@pytest.mark.parametrize("correct_note", ["Explain interception", ""], ids=["explicit-note", "question-fallback"])
def test_engine_persists_injected_failure(correct_note):
    store = Store(":memory:")
    grader = Mock()
    grader.grade.return_value = (False, "Explain why")
    engine = LearningEngine(store, grader=grader)
    topic = Topic("Spring", quiz_question="How does it work?", quiz_keywords=["proxy"], wrong_count=1)
    engine.push(topic)

    assert engine.grade_quiz(topic, "proxy", correct_note) == (False, "Explain why")
    grader.grade.assert_called_once_with("How does it work?", ["proxy"], "proxy")
    persisted, = store.topics()
    assert persisted.status == TopicStatus.NEEDS_RETRY
    assert persisted.wrong_count == 2
    error, = store.errors()
    assert error.source == topic.name
    assert persisted.misconception
    assert error.misconception == persisted.misconception
    assert error.correct_note == (correct_note or topic.quiz_question)
