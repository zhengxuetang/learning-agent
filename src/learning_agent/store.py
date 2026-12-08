import json, sqlite3
from pathlib import Path
from .models import Topic, TopicStatus, ErrorItem, CodingProblem

class Store:
    """SQLite persistence: topic states, error book, coding ledger."""
    def __init__(self, db_path="learning_agent.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS topics(name TEXT PRIMARY KEY, status TEXT, quiz_question TEXT, quiz_keywords TEXT, wrong_count INT, misconception TEXT);
        CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY, source TEXT, misconception TEXT, correct_note TEXT, streak_correct INT, archived INT);
        CREATE TABLE IF NOT EXISTS problems(leetcode_id INT PRIMARY KEY, title TEXT, status TEXT);
        """)
    def upsert_topic(self, t: Topic):
        self.conn.execute("INSERT OR REPLACE INTO topics VALUES (?,?,?,?,?,?)",
            (t.name, t.status.value, t.quiz_question, json.dumps(t.quiz_keywords), t.wrong_count, t.misconception)); self.conn.commit()
    def topics(self):
        out=[]
        for r in self.conn.execute("SELECT name,status,quiz_question,quiz_keywords,wrong_count,misconception FROM topics"):
            out.append(Topic(r[0], TopicStatus(r[1]), r[2], json.loads(r[3]), r[4], r[5]))
        return out
    def add_error(self, e: ErrorItem):
        self.conn.execute("INSERT INTO errors(source,misconception,correct_note,streak_correct,archived) VALUES (?,?,?,0,0)",
            (e.source, e.misconception, e.correct_note)); self.conn.commit()
    def errors(self, include_archived=False):
        q="SELECT source,misconception,correct_note,streak_correct,archived FROM errors"
        if not include_archived: q+=" WHERE archived=0"
        return [ErrorItem(*r[:3], r[3], bool(r[4])) for r in self.conn.execute(q)]

    def review_error(self, source: str, passed: bool) -> None:
        with self.conn:
            self.conn.execute(
                """
                UPDATE errors
                SET streak_correct = CASE WHEN :passed THEN streak_correct + 1 ELSE 0 END,
                    archived = CASE WHEN :passed AND streak_correct + 1 >= 2 THEN 1 ELSE 0 END
                WHERE source = :source AND archived = 0
                """,
                {"source": source, "passed": passed},
            )

    def upsert_problem(self, p: CodingProblem):
        self.conn.execute("INSERT OR REPLACE INTO problems VALUES (?,?,?)",(p.leetcode_id,p.title,p.status)); self.conn.commit()
    def problems(self):
        return [CodingProblem(*r) for r in self.conn.execute("SELECT leetcode_id,title,status FROM problems")]
