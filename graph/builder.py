from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from graph.state import AgentState
from graph.edges import route_after_grade, route_after_plan
from nodes.plan import plan_node
from nodes.quiz import quiz_node
from nodes.grade import grade_node
from nodes.reflect import reflect_node
from config import DB_PATH
import sqlite3

def build_graph():
    builder = StateGraph(AgentState)
    builder.add_node("plan", plan_node)
    builder.add_node("quiz", quiz_node)
    builder.add_node("grade", grade_node)
    builder.add_node("reflect", reflect_node)

    builder.add_edge(START, "plan")
    builder.add_conditional_edges("plan", route_after_plan)
    builder.add_edge("quiz", "grade")
    builder.add_conditional_edges("grade", route_after_grade)
    builder.add_edge("reflect", END)

    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    return builder.compile(checkpointer=checkpointer)