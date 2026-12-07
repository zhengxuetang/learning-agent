import sys; sys.path.insert(0,"src")
from learning_agent.store import Store
from learning_agent.engine import LearningEngine
from learning_agent.models import Topic, TopicStatus, CodingProblem

def make():
    s=Store(":memory:"); return s, LearningEngine(s)

def test_pushed_is_not_confirmed():
    s,e=make(); t=Topic("Spring", quiz_keywords=["代理"]); e.push(t)
    assert e.pending_queue()[0].status==TopicStatus.PUSHED_PENDING
    assert e.next_to_push(["JVM"]) is None  # blocked

def test_wrong_answer_goes_to_error_book_and_retry():
    s,e=make(); t=Topic("Spring", quiz_keywords=["不会回滚","代理"]); e.push(t)
    ok,_=e.grade_quiz(t,"会回滚")
    assert not ok and t.status==TopicStatus.NEEDS_RETRY and len(s.errors())==1

def test_correct_answer_confirms():
    s,e=make(); t=Topic("Spring", quiz_keywords=["不会回滚","代理"]); e.push(t)
    ok,_=e.grade_quiz(t,"不会回滚，因为没走代理")
    assert ok and t.status==TopicStatus.CONFIRMED

def test_learned_problem_never_reassigned():
    s,e=make(); s.upsert_problem(CodingProblem(206,"Reverse","learned")); s.upsert_problem(CodingProblem(3,"LC3","todo"))
    assert e.assign_problem([CodingProblem(206,"Reverse")]).leetcode_id==3
