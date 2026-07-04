import time
import functools

def track_llm_call(func):
    @functools.wraps(func)
    def wrapper(state: dict) -> dict:
        start = time.time()
        result_state = func(state)
        elapsed = time.time() - start

        result_state["per_turn_latency"] = state.get("per_turn_latency", []) + [elapsed]
        return result_state
    return wrapper