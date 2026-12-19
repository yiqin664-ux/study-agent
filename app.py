import sys
import os
import re
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from graph.builder import build_graph
from storage.metrics import MetricsCollector
from nodes.lecture import generate_lecture
from nodes.qa import answer_question, summarize_day
from tools.question_gen import generate_questions, generate_similar_question
from tools.grader import grade_batch, grade_answer
from nodes.reflect import reflect_node

st.set_page_config(page_title="学习路径规划 Agent", layout="wide")

st.markdown("""
<style>
div.st-key-title_bar {
    position: fixed !important;
    top: 3rem !important;
    left: 21rem !important;
    right: 0 !important;
    z-index: 99999 !important;
    background: #F8FAFC !important;
    padding: 0.4rem 2rem 0.4rem 2rem !important;
    border-bottom: 1px solid #E2E8F0;
}
.block-container {
    padding-top: 6.5rem !important;
    padding-bottom: 2rem;
}
div[data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 1rem 1.2rem;
}
.plan-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 1px 2px rgba(0,0,0,0.03);
}
.plan-day {
    display: inline-block;
    background: #EEF2FF;
    color: #4F46E5;
    font-weight: 700;
    border-radius: 8px;
    padding: 2px 10px;
    margin-right: 10px;
}
.plan-topic {font-weight: 700; font-size: 1.05rem; color: #1E293B;}
.plan-resource {color: #64748B; font-size: 0.9rem; margin-top: 4px;}
.plan-intro {color: #334155; font-size: 0.92rem; margin-top: 6px; line-height: 1.6;}
</style>
""", unsafe_allow_html=True)

# ---------- session 初始化 ----------
if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "metrics" not in st.session_state:
    st.session_state.metrics = MetricsCollector()
if "plan" not in st.session_state:
    st.session_state.plan = None
if "current_day" not in st.session_state:
    st.session_state.current_day = 1
if "questions" not in st.session_state:
    st.session_state.questions = []
if "answers" not in st.session_state:
    st.session_state.answers = {}
if "thread_id" not in st.session_state:
    st.session_state.thread_id = f"user_{int(time.time())}"
if "lecture" not in st.session_state:
    st.session_state.lecture = None
if "lecture_day" not in st.session_state:
    st.session_state.lecture_day = None
if "level_saved" not in st.session_state:
    st.session_state.level_saved = "零基础"
if "last_grade_result" not in st.session_state:
    st.session_state.last_grade_result = None
if "qa_version" not in st.session_state:
    st.session_state.qa_version = 0
if "qa_answer" not in st.session_state:
    st.session_state.qa_answer = None
if "similar_questions" not in st.session_state:
    st.session_state.similar_questions = {}
if "similar_results" not in st.session_state:
    st.session_state.similar_results = {}

graph = st.session_state.graph
metrics = st.session_state.metrics

# ---------- 固定标题两行 ----------
with st.container(key="title_bar"):
    st.title("学习路径规划与答疑 Agent")
    st.caption("Plan-and-Solve 生成计划 · 动态出题 · Reflection 调整计划")

# ---------- 目标表单 ----------
with st.form("goal_form"):
    col1, col2, col3 = st.columns([3, 1, 2])
    with col1:
        goal = st.text_input("学习目标", placeholder="例如：两天掌握操作系统文件系统核心概念", key="goal_input")
    with col2:
        days = st.number_input("计划天数", min_value=1, max_value=60, value=14, step=1, key="days_input")
    with col3:
        level = st.text_input("当前基础", placeholder="例如：有一点基础", key="level_input")
    submitted = st.form_submit_button("生成学习计划", type="primary", use_container_width=True)

if submitted:
    if not goal.strip():
        st.warning("请先填写学习目标")
    elif int(days) < 1:
        st.warning("计划天数至少为 1")
    else:
        st.session_state.thread_id = f"user_{int(time.time())}"
        st.session_state.level_saved = level.strip() or "零基础"
        with st.spinner("Agent 正在规划..."):
            t0 = time.time()
            result = graph.invoke(
                {
                    "goal": goal.strip(), "days": int(days),
                    "level": st.session_state.level_saved,
                    "plan": [], "current_day": 1, "questions": [],
                    "answers": {}, "accuracy": None, "weak_topics": [],
                    "adjusted": False, "error": None,
                },
                {"configurable": {"thread_id": st.session_state.thread_id}},
            )
            metrics.record_llm(time.time() - t0)
        if result.get("error"):
            st.error(f"生成失败：{result['error']}，已保留原计划。")
            metrics.record_task(False)
        else:
            st.session_state.plan = result["plan"]
            st.session_state.current_day = 1
            st.session_state.questions = []
            st.session_state.answers = {}
            st.session_state.lecture = None
            st.session_state.lecture_day = None
            st.session_state.last_grade_result = None
            st.session_state.qa_answer = None
            st.session_state.qa_version += 1
            st.session_state.similar_questions = {}   # 清空变式题
            st.session_state.similar_results = {}      # 清空变式题结果
            metrics.record_task(True)
            st.rerun()

# ---------- 侧边栏指标 ----------
with st.sidebar:
    st.header("运行指标")
    s = metrics.summary()
    st.metric("平均 LLM 耗时", f"{s['avg_llm_time']} s")
    st.metric("工具调用成功率", f"{s['tool_success_rate']:.0%}",
              help="工具1：generate_questions 动态出题；工具2：grade_answer 判分。成功调用 / 总调用")
    st.metric("任务完成率", f"{s['task_completion_rate']:.0%}")
    st.caption(f"出题 {metrics.tool_calls['gen']} 次 · 判分 {metrics.tool_calls['grade']} 次 · 失败 {metrics.tool_calls['fail']} 次")

if st.session_state.plan:
    st.subheader("学习计划")
    for d in st.session_state.plan:
        day_num = int(d.get("day", 0))
        is_current = day_num == int(st.session_state.current_day)
        border_style = "2px solid #4F46E5" if is_current else "1px solid #E2E8F0"

        intro_clean = re.sub(r"<[^>]+>", "", d.get("intro", ""))

        res = d.get("resource", {})
        res_html = ""
        if isinstance(res, dict) and (res.get("title") or res.get("url")):
            if res.get("url", "").startswith("http"):
                res_html = f'<div class="plan-resource">📚 <a href="{res["url"]}" target="_blank">{res.get("title") or res["url"]}</a></div>'
            else:
                res_html = f'<div class="plan-resource">📚 {res.get("title","")}</div>'

        st.markdown(f"""
        <div class="plan-card" style="border:{border_style}">
            <span class="plan-day">Day {day_num}</span>
            <span class="plan-topic">{d.get('topic','')}</span>
            {res_html}
            <div class="plan-intro">{intro_clean}</div>
        </div>
        """, unsafe_allow_html=True)

        if st.button(f"查看第 {day_num} 天详细内容", key=f"goto_day_{day_num}"):
            st.session_state.current_day = day_num
            st.session_state.questions = []
            st.session_state.answers = {}
            st.session_state.lecture = None
            st.session_state.lecture_day = None
            st.session_state.last_grade_result = None
            st.session_state.qa_answer = None
            st.session_state.qa_version += 1
            st.session_state.similar_questions = {}   # 清空变式题
            st.session_state.similar_results = {}      # 清空变式题结果
            st.rerun()

    current = next(
        (d for d in st.session_state.plan if int(d.get("day", 0)) == int(st.session_state.current_day)),
        None,
    )

    if current:
        st.divider()
        st.subheader(f"第 {current['day']} 天 · {current['topic']}")

        # 详细讲解
        if st.session_state.lecture_day != st.session_state.current_day:
            with st.spinner("正在生成详细讲解..."):
                t0 = time.time()
                intro_clean = re.sub(r"<[^>]+>", "", current.get("intro", ""))
                st.session_state.lecture = generate_lecture(
                    current["topic"], st.session_state.level_saved, intro_clean
                )
                metrics.record_llm(time.time() - t0)
                st.session_state.lecture_day = st.session_state.current_day

        if st.session_state.lecture:
            with st.container(border=True):
                st.markdown("#### 知识点详细讲解")
                st.markdown(st.session_state.lecture)
        elif current.get("intro"):
            intro_clean = re.sub(r"<[^>]+>", "", current["intro"])
            st.info(f"**今日要点**：{intro_clean}")

        # ---------- 出题按钮 ----------
        if not st.session_state.questions:
            st.markdown("#### 今日测验")
            if st.button("生成今日题目", type="primary", key="gen_quiz_btn"):
                with st.spinner("正在生成题目..."):
                    t0 = time.time()
                    questions = generate_questions(current.get("topic", "")[:20], count=3)
                    metrics.record_llm(time.time() - t0)
                if questions:
                    st.session_state.questions = questions
                    st.session_state.answers = {}
                    st.session_state.last_grade_result = None
                    st.session_state.similar_questions = {}   # 清空变式题
                    st.session_state.similar_results = {}      # 清空变式题结果
                    metrics.record_tool("gen", True)
                    st.rerun()
                else:
                    metrics.record_tool("gen", False)
                    st.warning("模型出题失败，已尝试降级本地题库；若仍无题目，请稍后重试或点击「进入下一天」。")

        # ---------- 答题区 ----------
        if st.session_state.questions:
            st.markdown("#### 今日测验")
            for q in st.session_state.questions:
                with st.container(border=True):
                    st.markdown(f"**{q['id']}**：{q['question']}")
                    qtype = q.get("type", "choice")
                    key_base = f"{st.session_state.thread_id}_{st.session_state.current_day}_{q['id']}"
                    if qtype == "choice":
                        options = q.get("options", [])
                        ans = st.radio("选择答案", options, key=f"q_{key_base}", label_visibility="collapsed")
                        st.session_state.answers[q["id"]] = ans
                    elif qtype == "judge":
                        ans = st.radio("判断", ["对", "错"], key=f"q_{key_base}", label_visibility="collapsed")
                        st.session_state.answers[q["id"]] = ans
                    else:
                        ans = st.text_input("填写答案", key=f"q_{key_base}", label_visibility="collapsed")
                        st.session_state.answers[q["id"]] = ans


            if st.button("提交答案", type="primary", key="submit_answers_btn"):
                with st.spinner("批改中..."):
                    try:
                        batch = grade_batch(st.session_state.questions, st.session_state.answers)
                    except Exception as e:
                        st.error(f"判分异常：{e}")
                        batch = {
                            "accuracy": 0,
                            "correct": 0,
                            "total": len(st.session_state.questions),
                            "details": [],
                            "weak": [],
                        }
                    metrics.record_tool("grade", True)


                    accuracy = batch["accuracy"]
                    weak = [w for w in batch["weak"] if w] or ([current.get("topic", "")] if accuracy < 0.6 else [])
                    weak = list(set(weak))

                    # 生成知识点总结 + 错题解析

                    with st.spinner("正在生成总结与错题解析..."):
                        t0 = time.time()
                        try:
                            summary = summarize_day(
                                current.get("topic", ""),
                                batch["details"],
                                st.session_state.level_saved,
                            )
                        except Exception as e:
                            summary = ""
                            st.warning(f"总结生成失败：{e}")
                        metrics.record_llm(time.time() - t0)

                    adjusted_plan = None
                    if accuracy < 0.6:
                        old_len = len(st.session_state.plan)
                        try:
                            adjusted = reflect_node({
                                "plan": st.session_state.plan,
                                "current_day": st.session_state.current_day,
                                "accuracy": accuracy,
                                "weak_topics": weak,
                            })
                        except Exception as e:
                            adjusted = {}
                            st.warning(f"反思调整失败：{e}，保持原计划不变。")
                        if adjusted.get("plan"):
                            new_plan = adjusted["plan"][:old_len]
                            for i, d in enumerate(new_plan, start=1):
                                d["day"] = i
                            st.session_state.plan = new_plan
                            adjusted_plan = new_plan

                    st.session_state.last_grade_result = {
                        "accuracy": accuracy,
                        "correct": batch["correct"],
                        "total": batch["total"],
                        "weak": weak,
                        "details": batch["details"],
                        "summary": summary,
                        "adjusted_plan": adjusted_plan,
                    }
                    # 注意：提交后不清空 similar_questions，保留错题变式题状态
                    st.rerun()

        # ---------- 判分反馈（题目下方） ----------
        if st.session_state.last_grade_result:
            gr = st.session_state.last_grade_result
            st.divider()
            st.subheader("批改结果与解析")
            st.success(f"正确率：{gr['accuracy']:.0%}（{gr['correct']}/{gr['total']}）")
            if gr.get("weak"):
                st.warning(f"薄弱知识点：{gr['weak']}")
            if gr.get("adjusted_plan"):
                st.info("正确率偏低，Agent 已反思并调整后续计划。")
                with st.expander("查看调整后的计划", expanded=True):
                    for d in gr["adjusted_plan"]:
                        st.markdown(f"- **Day {d['day']}**：{d['topic']}")

            # 知识点总结 + 错题解析（模型生成）
            if gr.get("summary"):
                with st.container(border=True):
                    st.markdown(gr["summary"])

            # 逐题明细
            st.markdown("#### 逐题明细")
            for d in gr.get("details", []):
                icon = "✅" if d.get("passed") else "❌"
                qid = d["id"]
                with st.container(border=True):
                    st.markdown(f"{icon} **{qid}**：{d['question']}")
                    st.caption(f"你的答案：{d.get('user_answer','') or '（未作答）'} ｜ 正确答案：{d.get('correct_answer','')}")
                    if not d.get("passed") and d.get("explanation"):
                        st.markdown(f"**解析**：{d['explanation']}")

                    # 错题：生成并做同类型题
                    if not d.get("passed"):
                        sim_key = f"{st.session_state.current_day}_{qid}"
                        if sim_key not in st.session_state.similar_questions:
                            if st.button("生成同类型题", key=f"gen_sim_{sim_key}"):
                                with st.spinner("正在生成同类型题..."):
                                    orig_q = next(
                                        (x for x in st.session_state.questions if x.get("id") == qid),
                                        None
                                    )
                                    if orig_q:
                                        sim_q = generate_similar_question(orig_q)
                                        if sim_q:
                                            st.session_state.similar_questions[sim_key] = sim_q
                                            st.session_state.similar_results.pop(sim_key, None)
                                            st.rerun()
                                        else:
                                            st.warning("同类型题生成失败，请重试。")
                        else:
                            sim_q = st.session_state.similar_questions[sim_key]
                            st.markdown("**同类型检验题**")
                            st.markdown(f"**{sim_q.get('id','sim')}**：{sim_q.get('question','')}")
                            sqtype = sim_q.get("type", "choice")
                            skey = f"sim_ans_{sim_key}"
                            if sqtype == "choice":
                                s_ans = st.radio(
                                    "选择答案",
                                    sim_q.get("options", []),
                                    key=skey,
                                    label_visibility="collapsed",
                                )
                            elif sqtype == "judge":
                                s_ans = st.radio(
                                    "判断", ["对", "错"],
                                    key=skey,
                                    label_visibility="collapsed",
                                )
                            else:
                                s_ans = st.text_input(
                                    "填写答案",
                                    key=skey,
                                    label_visibility="collapsed",
                                )

                            if st.button("检验答案", key=f"check_sim_{sim_key}"):
                                res = grade_answer(sim_q, s_ans)
                                st.session_state.similar_results[sim_key] = {
                                    "passed": bool(res.get("passed")),
                                    "explanation": res.get("explanation") or sim_q.get("explanation", ""),
                                    "user_answer": s_ans,
                                    "correct_answer": sim_q.get("answer", ""),
                                }
                                st.rerun()

                            if sim_key in st.session_state.similar_results:
                                sr = st.session_state.similar_results[sim_key]
                                if sr["passed"]:
                                    st.success("检验通过 ✅ 这道题的知识点已掌握")
                                else:
                                    st.error("检验未通过 ❌")
                                    st.caption(f"你的答案：{sr['user_answer']} ｜ 正确答案：{sr['correct_answer']}")
                                if sr.get("explanation"):
                                    st.markdown(f"**解析**：{sr['explanation']}")

        # ---------- 答疑 ----------
        st.divider()
        st.markdown("#### 向 Agent 提问")
        qa_key = f"qa_input_{st.session_state.current_day}_{st.session_state.qa_version}"
        user_q = st.text_input(
            "输入你的问题",
            key=qa_key,
            placeholder="例如：inode 和目录项有什么区别？",
        )
        if st.button("提问", key=f"qa_btn_{st.session_state.current_day}_{st.session_state.qa_version}"):
            if user_q.strip():
                with st.spinner("思考中..."):
                    ans = answer_question(
                        current["topic"], user_q.strip(), st.session_state.level_saved
                    )
                st.session_state.qa_answer = ans
                st.session_state.qa_version += 1
                st.rerun()
            else:
                st.warning("请输入问题")

        if st.session_state.qa_answer:
            st.markdown(f"**Agent 回答**：{st.session_state.qa_answer}")

        # ---------- 下一天 ----------
        st.divider()
        col_a, col_b = st.columns([1, 4])
        with col_a:
            if st.button("进入下一天", use_container_width=True, key="next_day_btn"):
                if int(st.session_state.current_day) < len(st.session_state.plan):
                    st.session_state.current_day += 1
                    st.session_state.questions = []
                    st.session_state.answers = {}
                    st.session_state.lecture = None
                    st.session_state.lecture_day = None
                    st.session_state.last_grade_result = None
                    st.session_state.qa_answer = None
                    st.session_state.qa_version += 1
                    st.session_state.similar_questions = {}   # 清空变式题
                    st.session_state.similar_results = {}      # 清空变式题结果
                    st.rerun()
                else:
                    st.success("已完成全部计划！")
else:
    st.info("在上方填写学习目标，点击「生成学习计划」开始")