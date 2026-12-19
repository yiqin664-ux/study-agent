from tools.question_gen import generate_questions

def quiz_node(state: dict) -> dict:
    current = next(
        (d for d in state["plan"] if d["day"] == state["current_day"]), None
    )
    if not current:
        return {"questions": [], "error": "no_plan_for_day"}
    # 用短 topic 出题，避免长标题导致模型困惑
    short_topic = current.get("topic", "")[:20]
    questions = generate_questions(short_topic, count=3)
    if not questions:
        return {"questions": [], "error": "no_questions_generated"}
    return {"questions": questions, "error": None}