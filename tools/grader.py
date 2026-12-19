import json
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, MODEL_NAME

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)


def _norm(s: str) -> str:
    return str(s).strip().replace(" ", "").lower()


def _judge_norm(s: str) -> str:
    v = _norm(s)
    if v in ("对", "正确", "true", "t", "yes", "是", "√"):
        return "true"
    if v in ("错", "错误", "false", "f", "no", "否", "×"):
        return "false"
    return v


def grade_answer(question: dict, user_answer: str) -> dict:
    qtype = question.get("type", "choice")
    answer = question.get("answer", "")
    user_ans = str(user_answer).strip()
    ans_norm = _norm(answer)

    if qtype == "judge":
        passed = _judge_norm(user_ans) == _judge_norm(answer)
        return {"passed": passed, "explanation": question.get("explanation", "")}

    if qtype == "choice":
        if _norm(user_ans) == ans_norm:
            return {"passed": True, "explanation": question.get("explanation", "")}
        if ans_norm in ("a", "b", "c", "d") and _norm(user_ans)[:1] == ans_norm:
            return {"passed": True, "explanation": question.get("explanation", "")}
        if ans_norm and (_norm(ans_norm) in _norm(user_ans) or _norm(user_ans) in _norm(ans_norm)):
            return {"passed": True, "explanation": question.get("explanation", "")}
        return {"passed": False, "explanation": question.get("explanation", "")}

    if qtype == "fill":
        passed = _norm(user_ans) == ans_norm
        return {"passed": passed, "explanation": question.get("explanation", "")}

    # code 题：模型判分
    prompt = f"""题目：{question.get('question','')}
参考答案：{answer}
用户代码：{user_ans}
判断功能是否等价。输出JSON：{{"passed": true/false, "reason": "..."}}"""
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        return json.loads(resp.choices[0].message.content)
    except Exception:
        return {"passed": False, "reason": "判分服务暂不可用"}


def grade_batch(questions: list, answers: dict) -> dict:
    """批量判分，返回逐题明细与汇总"""
    details = []
    correct = 0
    weak = []
    for q in questions:
        user_ans = answers.get(q.get("id", ""), "")
        res = grade_answer(q, user_ans)
        passed = bool(res.get("passed"))
        if passed:
            correct += 1
        details.append({
            "id": q.get("id", ""),
            "question": q.get("question", ""),
            "type": q.get("type", "choice"),
            "user_answer": user_ans,
            "correct_answer": q.get("answer", ""),
            "passed": passed,
            "explanation": res.get("explanation") or res.get("reason") or q.get("explanation", ""),
        })
        if not passed:
            weak.append(q.get("topic", ""))  # 题目可能没 topic，兜底由外部补

    total = len(questions)
    accuracy = correct / total if total else 0
    return {
        "accuracy": accuracy,
        "correct": correct,
        "total": total,
        "details": details,
        "weak": [w for w in weak if w],
    }