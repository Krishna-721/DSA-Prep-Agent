import time
import json
import os
import random

from core.state import DSAPrepState
from core.nodes import present_problem, evaluate_approach, generate_hint, log_session, reveal_and_log
from core.routes import route_after_evaluation
from core.persistence import save_session


def load_problem_bank(path="problems/problem_bank.json") -> list[dict]:
    with open(path) as f:
        return json.load(f)


def list_problem_files() -> list[str]:
    return [f for f in os.listdir("problems") if f.endswith(".json")]


def choose_problem() -> str:
    problem_files = list_problem_files()

    print("\nHow would you like to pick a problem?")
    print("1. Choose from the bank")
    print("2. Random")
    mode = input("Enter 1 or 2: ").strip()

    if mode == "2":
        chosen = random.choice(problem_files)
        print(f"\nRandomly selected: {chosen}")
        return f"problems/{chosen}"

    print("\nAvailable problems:")
    for i, f in enumerate(problem_files, 1):
        print(f"{i}. {f}")

    choice = input("\nPick a problem number: ").strip()
    return f"problems/{problem_files[int(choice) - 1]}"



def init_state(problem: dict) -> DSAPrepState:
    return {
        "problem_text": problem["problem_text"],
        "ground_truth_approach": problem["ground_truth_approach"],
        "ground_truth_complexity": problem["ground_truth_complexity"],
        "problem_pattern": problem["problem_pattern"],
        "conversation_history": [],
        "phase": "problem_presented",
        "hint_count": 0,
        "accuracy_history": [],
        "session_start_time": time.time(),
        "session_end_time": None,
        "per_turn_latency": [],
        "per_turn_tokens": [],
        "user_response_times": [],
        "final_outcome": None,
        "final_attempt_tier": None,
        "latest_user_input": None,
        "latest_gap_reasoning": None,
    }


def run_session(problem_path: str):
    problem = load_problem(problem_path)
    state = init_state(problem)

    state = present_problem(state)
    print(f"\nAgent: {state['conversation_history'][-1]['content']}\n")

    while state["phase"] not in ("solved", "gave_up"):
        q_shown_time = time.time()
        user_input = input("You: ")
        response_time = time.time() - q_shown_time
        state["user_response_times"].append(response_time)

        state["latest_user_input"] = user_input
        state["conversation_history"].append(
            {"role": "user", "content": user_input, "timestamp": time.time()}
        )

        state = evaluate_approach(state)
        next_node = route_after_evaluation(state)

        if next_node == "log_session":
            state = log_session(state)
            print(f"\nAgent: Correct and optimal! Great job.\n")
        elif next_node == "reveal_and_log":
            state = reveal_and_log(state)
            print(f"\nAgent: {state['conversation_history'][-1]['content']}\n")
        else:
            state = generate_hint(state)
            print(f"\nAgent: {state['conversation_history'][-1]['content']}\n")

    print("\n--- Session Summary ---")
    print(f"Outcome: {state['final_outcome']}")
    print(f"Tier: {state['final_attempt_tier']}")
    print(f"Hints used: {state['hint_count']}")
    print(f"Total time: {state['session_end_time'] - state['session_start_time']:.1f}s")
    print(f"Avg agent latency: {sum(state['per_turn_latency'])/len(state['per_turn_latency']):.2f}s")
    print(f"Accuracy trend: {[a['score'] for a in state['accuracy_history']]}")

    save_session(state)


if __name__ == "__main__":
    problem_path = choose_problem()
    run_session(problem_path)