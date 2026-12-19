import re
import json
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, MODEL_NAME

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

def _clean(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return re.sub(r"<[^>]+>", "", text).strip()

def plan_node(state: dict) -> dict:
    prompt = open("prompts/plan.txt", encoding="utf-8").read().format(
        goal=state["goal"], level=state["level"], days=state["days"]
    )
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        text = resp.choices[0].message.content.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        plan = json.loads(text)["plan"]
        plan = plan[: state["days"]]
        for i, d in enumerate(plan, start=1):
            d["day"] = i
            d["topic"] = _clean(d.get("topic", ""))
            d["intro"] = _clean(d.get("intro", ""))
        print(f"[DEBUG] 计划生成：{len(plan)} 天")
        return {"plan": plan, "current_day": 1, "error": None}
    except Exception as e:
        print(f"[DEBUG] 计划生成失败：{type(e).__name__}: {e}")
        return {"plan": [], "current_day": 1, "error": f"plan_failed: {e}"}