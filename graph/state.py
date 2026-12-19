from typing import TypedDict, List, Dict, Optional

class AgentState(TypedDict):
    goal: str
    days: int
    level: str
    plan: List[Dict]              # 每日计划
    current_day: int
    questions: List[Dict]         # 当日题目
    answers: Dict[str, str]       # 用户答案
    accuracy: Optional[float]
    weak_topics: List[str]
    adjusted: bool                # 是否已触发过反思调整
    error: Optional[str]          # 结构化错误信息