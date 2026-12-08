from .models import Topic, TopicStatus, ErrorItem, CodingProblem
from .store import Store

class LearningEngine:
    """Core rules (the resume-worthy part):
    1. Pushed != learned. Only a passed quiz or explicit confirmation confirms a topic.
    2. Queue is FIFO: head unconfirmed -> no new topic is pushed.
    3. Wrong answer -> explain + retry + error book; 2 consecutive correct reviews archive it.
    4. Coding problems already learned are never assigned again.
    """
    def __init__(self, store: Store, grader=None):
        self.store = store
        self.grader = grader
    # --- topic queue ---
    def pending_queue(self):
        return [t for t in self.store.topics() if t.status in (TopicStatus.PUSHED_PENDING, TopicStatus.NEEDS_RETRY)]
    def next_to_push(self, curriculum: list):
        if self.pending_queue(): return None   # blocked by unconfirmed head
        done={t.name for t in self.store.topics() if t.status==TopicStatus.CONFIRMED}
        return next((c for c in curriculum if c not in done), None)
    def push(self, topic: Topic):
        topic.status=TopicStatus.PUSHED_PENDING; self.store.upsert_topic(topic)
    # --- grading ---
    def grade_quiz(self, topic: Topic, answer: str, correct_note: str=""):
        if self.grader is None:
            ans=answer.lower()
            ok=all(k.lower() in ans for k in topic.quiz_keywords)
            message = "confirmed" if ok else "needs_retry: explain the principle, then let the learner re-answer"
            misconception = f"quiz failed: expected keywords {topic.quiz_keywords}"
        else:
            ok, message = self.grader.grade(topic.quiz_question, topic.quiz_keywords, answer)
            misconception = f"quiz failed: {message}"
        if ok:
            topic.status=TopicStatus.CONFIRMED; self.store.upsert_topic(topic); return True, message
        topic.status=TopicStatus.NEEDS_RETRY; topic.wrong_count+=1
        topic.misconception = misconception
        self.store.upsert_topic(topic)
        self.store.add_error(ErrorItem(topic.name, topic.misconception, correct_note or topic.quiz_question))
        return False, message
    def confirm_explicitly(self, topic: Topic):
        topic.status=TopicStatus.CONFIRMED; self.store.upsert_topic(topic)

    def review_error(self, source: str, passed: bool) -> None:
        self.store.review_error(source, passed)

    # --- coding ledger ---
    def assign_problem(self, candidates: list):
        learned={p.leetcode_id for p in self.store.problems() if p.status=="learned"}
        todo=[p for p in self.store.problems() if p.status=="todo"]
        if todo: return todo[0]
        return next((c for c in candidates if c.leetcode_id not in learned), None)
    # --- daily plan ---
    def daily_plan(self, hours=8.0):
        q=self.pending_queue()
        plan={"follow_up":[t.name for t in q], "new_topic": None if q else self.next_to_push([]),
              "error_reviews":[e.source for e in self.store.errors()],
              "coding":[p.title for p in self.store.problems() if p.status=="todo"]}
        return plan
