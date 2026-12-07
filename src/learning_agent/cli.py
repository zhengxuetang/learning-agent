import argparse, json
from .store import Store
from .engine import LearningEngine
from .models import Topic, CodingProblem

def seed(store):
    data=json.load(open("data/seed.json", encoding="utf-8"))
    for t in data["topics"]:
        from .models import TopicStatus
        store.upsert_topic(Topic(t["name"], TopicStatus(t["status"]), t.get("quiz_question",""), t.get("quiz_keywords",[])))
    for p in data["problems"]: store.upsert_problem(CodingProblem(p["id"], p["title"], p["status"]))

def main():
    ap=argparse.ArgumentParser(prog="learning-agent"); ap.add_argument("cmd", choices=["seed","plan","queue"]); a=ap.parse_args()
    store=Store(); eng=LearningEngine(store)
    if a.cmd=="seed": seed(store); print("seeded")
    elif a.cmd=="queue": print([t.name+":"+t.status.value for t in eng.pending_queue()])
    else: print(json.dumps(eng.daily_plan(), ensure_ascii=False, indent=2))
if __name__=="__main__": main()
