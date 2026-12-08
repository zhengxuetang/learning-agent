def render_daily_push(engine) -> str:
    """Render the 07:00 learning digest from the current plan and queue."""
    plan = engine.daily_plan()
    queue = engine.pending_queue()
    questions = {topic.name: topic.quiz_question for topic in queue}
    follow_up = plan["follow_up"] or [topic.name for topic in queue]

    lines = ["07:00 Daily Learning Digest"]
    if follow_up:
        for name in follow_up:
            lines.append(f"- Follow-up: {name}")
            question = questions.get(name)
            if question:
                lines.append(f"  Self-test: {question}")
    elif plan["new_topic"]:
        lines.append(f"- New topic: {plan['new_topic']}")
    else:
        lines.append("No topics scheduled.")

    return "\n".join(lines)
