import json

from core.state import DSAPrepState
from core.nodes import present_problem, evaluate_approach, generate_hint, log_session, reveal_and_log

from core.routes import route_after_evaluation
import time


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


def run_scripted_session(problem: dict, scripted_inputs: list[str], max_turns=6) -> dict:
    """Runs a session with pre-scripted 'user' answers instead of interactive input()."""
    state = init_state(problem)
    state = present_problem(state)

    turn_idx = 0
    while state["phase"] not in ("solved", "gave_up") and turn_idx < max_turns:
        if turn_idx >= len(scripted_inputs):
            break  # ran out of scripted answers, stop here

        user_input = scripted_inputs[turn_idx]
        state["latest_user_input"] = user_input
        state["conversation_history"].append(
            {"role": "user", "content": user_input, "timestamp": time.time()}
        )

        state = evaluate_approach(state)
        next_node = route_after_evaluation(state)

        if next_node == "log_session":
            state = log_session(state)
        elif next_node == "reveal_and_log":
            state = reveal_and_log(state)
        else:
            state = generate_hint(state)

        turn_idx += 1

    return state


def test_correct_answer_solves_immediately(problem):
    """A correct, complete answer should reach 'solved' with 0 hints."""
    state = run_scripted_session(problem, [problem["ground_truth_approach"]])
    assert state["phase"] == "solved", f"FAIL: expected solved, got {state['phase']}"
    assert state["final_outcome"] == "solved"
    print(f"  [PASS] Correct-answer test — hints used: {state['hint_count']}")


def test_give_up_reveals_answer(problem):
    """Explicitly asking for the answer should trigger reveal_and_log."""
    state = run_scripted_session(problem, ["I don't know, please give me the answer"])
    assert state["phase"] == "gave_up", f"FAIL: expected gave_up, got {state['phase']}"
    assert state["final_outcome"] == "gave_up"
    print(f"  [PASS] Give-up test — outcome: {state['final_outcome']}")


def test_wrong_answer_gets_hint(problem):
    """A clearly wrong but earnest approach should trigger a hint, not immediate solve/give-up"""
    state = run_scripted_session(problem, ["I would use a nested loop to check every single pair combination one by one"], max_turns=1)
    latest_score = state["accuracy_history"][-1]["score"]
    assert latest_score in ("wrong_direction", "correct_suboptimal"), \
        f"FAIL: expected wrong/suboptimal, got {latest_score}"
    print(f"  [PASS] Wrong-answer test — scored: {latest_score}")


def run_all_tests():
    with open("problems/problem_bank.json") as f:
        problems = json.load(f)

    print(f"\nRunning test suite across {len(problems)} problems...\n")

    passed, failed = 0, 0
    for i, problem in enumerate(problems, 1):
        print(f"--- Problem {i}/{len(problems)}: {problem['problem_pattern']} ---")
        try:
            test_correct_answer_solves_immediately(problem)
            test_give_up_reveals_answer(problem)
            test_wrong_answer_gets_hint(problem)
            passed += 1
        except AssertionError as e:
            print(f"  [FAIL] {e}")
            failed += 1
        print()

    print(f"\n{'='*40}")
    print(f"RESULTS: {passed} problems passed all checks, {failed} had failures")
    print(f"{'='*40}\n")


if __name__ == "__main__":
    run_all_tests()