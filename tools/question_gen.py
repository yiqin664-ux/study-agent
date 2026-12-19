import json
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, MODEL_NAME, SEED_PATH

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

def generate_questions(topic: str, count: int = 3) -> list:
    prompt = open("prompts/quiz.txt", encoding="utf-8").read().format(
        topic=topic, count=count
    )
    for attempt in range(2):
        try:
            resp = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            raw = resp.choices[0].message.content
            print(f"[DEBUG] 出题原始返回前200字：{raw[:200]}")
            text = raw.strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(text)
            questions = data.get("questions", [])
            if questions:
                print(f"[DEBUG] 出题成功：{len(questions)} 道")
                return questions
            print(f"[DEBUG] questions 为空，第 {attempt+1} 次")
        except Exception as e:
            print(f"[DEBUG] 出题失败（第 {attempt+1} 次）：{type(e).__name__}: {e}")
    return _fallback_seed(topic, count)

def _fallback_seed(topic: str, count: int) -> list:
    try:
        with open(SEED_PATH, encoding="utf-8") as f:
            bank = json.load(f)
        matched = [q for q in bank if topic[:4] in q.get("topic", "") or q.get("topic", "")[:4] in topic]
        return matched[:count]
    except Exception:
        return []
    

def generate_similar_question(original: dict) -> dict:
    """针对一道错题生成同类型、同知识点的变式题"""
    prompt = f"""请根据下面这道错题，生成一道同类型、同知识点、但题干和选项不同的变式题。

原题：
- 类型：{original.get('type','choice')}
- 题干：{original.get('question','')}
- 选项：{original.get('options', [])}
- 正确答案：{original.get('answer','')}
- 解析：{original.get('explanation','')}

输出 JSON 对象，包含 "question" 字段，值为一个题目对象，包含：
- id: "sim_" + 原题id
- type: 与原题相同
- question: 新题干
- options: 若为 choice，给 4 个选项；否则可省略
- answer: 新题的正确答案
- explanation: 新题解析

只输出 JSON，不要 markdown 代码块，不要多余文字。"""
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        text = resp.choices[0].message.content.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        data = json.loads(text)
        q = data.get("question") or data
        if isinstance(q, dict) and q.get("question"):
            q.setdefault("id", f"sim_{original.get('id','q')}")
            return q
    except Exception as e:
        print(f"[DEBUG] 变式题生成失败：{type(e).__name__}: {e}")
    return {}