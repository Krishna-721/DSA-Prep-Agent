from langgraph.graph import StateGraph, END
from core.state import DSAPrepState
from core.nodes import present_problem, evaluate_approach, generate_hint, log_session
from core.routes import route_after_evaluation
from core.nodes import reveal_and_log

def build_graph():
    graph = StateGraph(DSAPrepState)

    graph.add_node("present_problem", present_problem)
    graph.add_node("evaluate_approach", evaluate_approach)
    graph.add_node("generate_hint", generate_hint)
    graph.add_node("log_session", log_session)
    graph.add_node("reveal_and_log", reveal_and_log)
    
    graph.set_entry_point("present_problem")

    graph.add_conditional_edges(
        "evaluate_approach",
        route_after_evaluation,
        {"log_session": "log_session", "generate_hint": "generate_hint", "reveal_and_log": "reveal_and_log"}
    )
    graph.add_edge("log_session", END)

    return graph.compile()