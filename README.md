# 学习路径规划与答疑 Agent

基于 LangGraph + DeepSeek + Streamlit 的个性化学习智能体。

## 功能
- Plan-and-Solve 生成分日学习计划
- 动态出题 + 混合判分
- Reflection 根据测验结果调整计划
- 知识点详细讲解、错题解析、同类型题检验、答疑

## 运行
1. pip install -r requirements.txt
2. 复制 .env.example 为 .env，填入 DeepSeek API Key
3. streamlit run app.py

## 结构
- app.py：Streamlit 界面
- graph/：LangGraph 状态图
- nodes/：计划、出题、判分、反思、讲解、答疑节点
- tools/：出题与判分工具
- prompts/：提示词模板
