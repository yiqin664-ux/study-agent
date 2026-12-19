from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, MODEL_NAME

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

def answer_question(topic: str, question: str, level: str = "零基础") -> str:
    prompt = f"""你是一个课程答疑助手。当前学习知识点：{topic}
学习者基础：{level}
学习者提问：{question}

请用清晰、具体的中文回答，必要时举例。控制在 200-400 字。"""
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        print(f"[DEBUG] 答疑失败：{e}")
        return "答疑服务暂不可用，请稍后再试。"
    

def summarize_day(topic: str, details: list, level: str = "零基础") -> str:
    """基于本轮答题情况生成知识点总结和错题讲解"""
    wrong = [d for d in details if not d.get("passed")]
    wrong_text = "\n".join(
        f"- 题目：{d['question']}\n  你的答案：{d['user_answer']}\n  正确答案：{d['correct_answer']}\n  解析：{d.get('explanation','')}"
        for d in wrong
    ) or "本轮无错题。"
    prompt = f"""当前学习知识点：{topic}
学习者基础：{level}
本轮测验共 {len(details)} 题，答对 {sum(1 for d in details if d.get('passed'))} 题。
错题详情：
{wrong_text}

请输出两部分（Markdown 格式，总字数 300-500 字）：
### 知识点总结
结合本轮题目，总结该知识点的核心要点，帮用户巩固。
### 错题解析
针对上面每道错题，逐题说明错在哪里、正确思路是什么；若没有错题，则写“本轮全部答对，建议继续保持。”

只输出这两部分正文，不要 JSON，不要客套话。"""
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        print(f"[DEBUG] 总结生成失败：{e}")
        return ""    