import time
import os
from typing import Literal
from pydantic import BaseModel
from langchain_groq import ChatGroq
from core.observability import track_llm_call
from core.utils import strip_think_tags

from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

llm = ChatGroq(model="qwen/qwen3-32b", temperature=0.3,
                groq_api_key=os.getenv("GROQ_API_KEY"))


class ApproachEvaluation(BaseModel):
    score: Literal["optimal_and_correct", "correct_suboptimal", "wrong_direction", "user_gave_up"]
    gap_reasoning: str


def _token_entry(response):
    meta = getattr(response, "usage_metadata", None) or {}
    return {
        "input": meta.get("input_tokens", 0),
        "output": meta.get("output_tokens", 0),
    }


@track_llm_call
def present_problem(state: dict) -> dict:
    prompt = f"""You are a DSA interview coach. A user has submitted this problem:

{state['problem_text']}

Acknowledge the problem briefly and ask them to describe their approach.
Do not give any hints or solution direction yet."""

    response = llm.invoke(prompt)
    turn = {"role": "agent", "content": strip_think_tags(response.content), "timestamp": time.time()}

    return {
        **state,
        "conversation_history": state["conversation_history"] + [turn],
        "phase": "awaiting_approach",
        "per_turn_tokens": state.get("per_turn_tokens", []) + [_token_entry(response)],
    }


@track_llm_call
def evaluate_approach(state: dict) -> dict:
    structured_llm = llm.with_structured_output(ApproachEvaluation)

    prompt = f"""You are an expert DSA judge. You know the optimal approach for this problem.

Problem: {state['problem_text']}
Optimal approach (DO NOT reveal this to the user): {state['ground_truth_approach']}
Optimal complexity: {state['ground_truth_complexity']}

The user's latest approach: {state['latest_user_input']}

Score this approach and give internal gap reasoning (NOT shown to user) that a
hint-generator can use to nudge them WITHOUT revealing the answer. If the user is explicitly asking for the answer, expressing they don't know, or want to give up, score it as "user_gave_up"."""

    result: ApproachEvaluation = structured_llm.invoke(prompt)

    turn_number = len(state["conversation_history"])
    entry = {
        "turn_number": turn_number,
        "score": result.score,
        "gap_reasoning": result.gap_reasoning,
        "timestamp": time.time(),
    }

    return {
        **state,
        "accuracy_history": state["accuracy_history"] + [entry],
        "latest_gap_reasoning": result.gap_reasoning,
        "phase": "evaluating_approach",
        # structured output doesn't expose usage_metadata the same way; approximate 0 for now
        "per_turn_tokens": state.get("per_turn_tokens", []) + [{"input": 0, "output": 0}],
    }


@track_llm_call
def generate_hint(state: dict) -> dict:
    prompt = f"""You are a DSA coach giving a nudge, not the answer.

The user's approach has this gap: {state['latest_gap_reasoning']}

Give ONE short, encouraging nudge (1-2 sentences) that points them toward rethinking,
without revealing the specific technique or algorithm name."""

    response = llm.invoke(prompt)
    turn = {"role": "agent", "content": strip_think_tags(response.content), "timestamp": time.time()}

    return {
        **state,
        "conversation_history": state["conversation_history"] + [turn],
        "hint_count": state["hint_count"] + 1,
        "phase": "hint_given",
        "per_turn_tokens": state.get("per_turn_tokens", []) + [_token_entry(response)],
    }

def reveal_and_log(state: dict) -> dict:
    hint_count = state["hint_count"]
    tier = "Sharp" if hint_count <= 1 else "Solid" if hint_count <= 3 else "Persistent"

    reveal_msg = f"No worries — here's the approach: {state['ground_truth_approach']} ({state['ground_truth_complexity']})"
    turn = {"role": "agent", "content": reveal_msg, "timestamp": time.time()}

    return {
        **state,
        "conversation_history": state["conversation_history"] + [turn],
        "session_end_time": time.time(),
        "final_outcome": "gave_up",
        "final_attempt_tier": tier,
        "phase": "gave_up",
    }

def log_session(state: dict) -> dict:
    hint_count = state["hint_count"]
    tier = "Sharp" if hint_count <= 1 else "Solid" if hint_count <= 3 else "Persistent"

    return {
        **state,
        "session_end_time": time.time(),
        "final_outcome": "solved",
        "final_attempt_tier": tier,
        "phase": "solved",
    }