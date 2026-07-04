import json
import os
from collections import defaultdict

def load_all_sessions(session_dir="session_audits") -> list[dict]:
    sessions = []
    for fname in os.listdir(session_dir):
        if fname.endswith(".json"):
            with open(os.path.join(session_dir, fname)) as f:
                sessions.append(json.load(f))
    return sessions


def analyze(sessions: list[dict]):
    if not sessions:
        print("No sessions found yet. Solve a few problems first!")
        return

    # sort by session_start_time to get chronological order
    sessions.sort(key=lambda s: s["session_start_time"])

    print(f"\n{'='*50}")
    print(f"DSA PREP ANALYTICS — {len(sessions)} session(s)")
    print(f"{'='*50}\n")

    # 1. Outcome breakdown
    outcomes = defaultdict(int)
    for s in sessions:
        outcomes[s.get("final_outcome", "unknown")] += 1

    print("-- Outcome breakdown --")
    for outcome, count in outcomes.items():
        pct = (count / len(sessions)) * 100
        print(f"  {outcome}: {count} ({pct:.0f}%)")

    # 2. Per-pattern performance
    pattern_stats = defaultdict(lambda: {"count": 0, "total_hints": 0, "solved": 0})
    for s in sessions:
        pattern = s.get("problem_pattern", "unknown")
        pattern_stats[pattern]["count"] += 1
        pattern_stats[pattern]["total_hints"] += s.get("hint_count", 0)
        if s.get("final_outcome") == "solved":
            pattern_stats[pattern]["solved"] += 1

    print("\n-- Per-pattern performance --")
    for pattern, stats in pattern_stats.items():
        avg_hints = stats["total_hints"] / stats["count"]
        solve_rate = (stats["solved"] / stats["count"]) * 100
        print(f"  {pattern}: {stats['count']} attempt(s), "
              f"avg hints {avg_hints:.1f}, solve rate {solve_rate:.0f}%")

    # 3. Hint count trend over time (are you improving?)
    print("\n-- Hint count trend (chronological) --")
    trend = [s.get("hint_count", 0) for s in sessions]
    print(f"  {trend}")
    if len(trend) >= 2:
        first_half = trend[: len(trend) // 2]
        second_half = trend[len(trend) // 2 :]
        avg_first = sum(first_half) / len(first_half)
        avg_second = sum(second_half) / len(second_half)
        direction = "improving" if avg_second < avg_first else "needs more practice"
        print(f"  Early avg: {avg_first:.1f} hints | Recent avg: {avg_second:.1f} hints → {direction}")

    # 4. Agent performance (observability half)
    all_latencies = []
    total_tokens = 0
    for s in sessions:
        all_latencies.extend(s.get("per_turn_latency", []))
        for t in s.get("per_turn_tokens", []):
            total_tokens += t.get("input", 0) + t.get("output", 0)

    print("\n-- Agent observability --")
    if all_latencies:
        print(f"  Avg LLM call latency: {sum(all_latencies)/len(all_latencies):.2f}s")
        print(f"  Max latency: {max(all_latencies):.2f}s")
    print(f"  Total tokens used across all sessions: {total_tokens}")

    print(f"\n{'='*50}\n")


if __name__ == "__main__":
    sessions = load_all_sessions()
    analyze(sessions)