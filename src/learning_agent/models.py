from dataclasses import dataclass, field
from enum import Enum

class TopicStatus(str, Enum):
    NOT_STARTED="not_started"
    PUSHED_PENDING="pushed_pending"      # pushed != learned
    NEEDS_RETRY="needs_retry"
    CONFIRMED="confirmed"                # only via quiz pass or explicit confirmation

@dataclass
class Topic:
    name: str
    status: TopicStatus = TopicStatus.NOT_STARTED
    quiz_question: str = ""
    quiz_keywords: list = field(default_factory=list)  # all must appear (case-insensitive)
    wrong_count: int = 0
    misconception: str = ""   # recorded when answered wrong

@dataclass
class ErrorItem:
    source: str
    misconception: str
    correct_note: str
    streak_correct: int = 0   # archived only after 2 consecutive correct reviews
    archived: bool = False

@dataclass
class CodingProblem:
    leetcode_id: int
    title: str
    status: str = "todo"      # learned | todo | submitted | passed
