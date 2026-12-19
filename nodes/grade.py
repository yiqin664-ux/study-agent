from tools.grader import grade_answer

def grade_node(state: dict) -> dict:
    questions = state.get("questions", [])
    answers = state.get("answers", {})
    if not questions:
        return {"accuracy": None, "weak_topics": [], "error": "no_questions"}

    correct = 0
    weak = []
    for q in questions:
        user_ans = answers.get(q["id"], "")
        result = grade_answer(q, user_ans)
        if result.get("passed"):
            correct += 1
        else:
            weak.append(q.get("topic", state["plan"][state["current_day"]-1]["topic"]))

    accuracy = correct / len(questions)
    return {
        "accuracy": accuracy,
        "weak_topics": list(set(weak)),
        "error": None,
    }