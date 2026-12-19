from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, MODEL_NAME

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

def generate_lecture(topic: str, level: str = "零基础", intro: str = "") -> str:
    prompt = open("prompts/lecture.txt", encoding="utf-8").read().format(
        topic=topic, level=level
    )
    if intro:
        prompt += f"\n\n当天摘要参考：{intro}"
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        print(f"[DEBUG] 讲解生成失败：{type(e).__name__}: {e}")
        return ""