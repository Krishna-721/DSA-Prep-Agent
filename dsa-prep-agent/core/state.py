from typing import TypedDict, Optional

class Turn(TypedDict):
    role: str
    content: str
    timestamp: float

class AccuracyEntry(TypedDict):
    turn_number: int
    score: str
    gap_reasoning: str
    timestamp: float

class DSAPrepState(TypedDict):
    problem_text: str
    ground_truth_approach: str
    ground_truth_complexity: str
    problem_pattern: str

    conversation_history: list[Turn]
    phase: str

    hint_count: int
    accuracy_history: list[AccuracyEntry]

    session_start_time: float
    session_end_time: Optional[float]
    per_turn_latency: list[float]
    per_turn_tokens: list[dict]
    user_response_times: list[float]

    final_outcome: Optional[str]
    final_attempt_tier: Optional[str]

    latest_user_input: Optional[str]
    latest_gap_reasoning: Optional[str]