from langgraph.graph import END

def route_after_grade(state: dict) -> str:
    """条件边：正确率低于阈值走反思，否则结束本轮"""
    if state.get("error"):
        return END
    accuracy = state.get("accuracy")
    if accuracy is not None and accuracy < 0.6:
        return "reflect"
    return END

def route_after_plan(state: dict) -> str:
    if state.get("error"):
        return END
    return "quiz"