def route_after_evaluation(state: dict) -> str:
    latest_score = state["accuracy_history"][-1]["score"]

    if latest_score == "optimal_and_correct":
        return "log_session"
    elif latest_score == "user_gave_up":
        return "reveal_and_log"
    else:
        return "generate_hint"