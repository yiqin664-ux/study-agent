import json
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, MODEL_NAME

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)


def reflect_node(state: dict) -> dict:
    plan = state.get("plan", [])
    current_day = int(state.get("current_day", 1))
    accuracy = state.get("accuracy") or 0.0
    weak_topics = state.get("weak_topics", [])

    remaining = [d for d in plan if int(d.get("day", 0)) > current_day]
    if not remaining:
        print("[DEBUG] 无剩余计划可调整")
        return {"plan": plan, "adjusted": False, "error": None}

    prompt = open("prompts/reflect.txt", encoding="utf-8").read().format(
        day=current_day,
        accuracy=f"{accuracy:.0%}",
        weak_topics=weak_topics,
        remaining=json.dumps(remaining, ensure_ascii=False),
    )
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        text = resp.choices[0].message.content.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        adjusted = json.loads(text)["plan"]

        completed = [d for d in plan if int(d.get("day", 0)) <= current_day]
        merged = completed + adjusted

        # 关键：截断到原计划总天数，防止反思增加天数
        target_len = len(plan)
        merged = merged[:target_len]
        for i, d in enumerate(merged, start=1):
            d["day"] = i
            d.setdefault("intro", "")
        print(f"[DEBUG] 反思调整完成，保持总天数 {len(merged)}（原 {target_len}）")
        return {"plan": merged, "adjusted": True, "error": None}
    except Exception as e:
        print(f"[DEBUG] 反思调整失败：{type(e).__name__}: {e}")
        return {"plan": plan, "adjusted": False, "error": f"reflect_failed: {e}"}