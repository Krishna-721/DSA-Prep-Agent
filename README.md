# DSA Interview Prep Agent

An AI-powered DSA (Data Structures & Algorithms) interview coach built with **LangGraph**, designed to simulate a real technical interviewer: it never gives away the answer, nudges you toward the optimal approach through hints, and tracks your performance over time.

Built as a project to fill a personal skill gap (agent design, evaluation frameworks, and LLM observability)

---

## What it does

1. You paste a DSA problem.
2. The agent asks you to describe your approach — no hints yet.
3. A **judge node** silently scores your approach against a known optimal solution (which you never see).
4. If your approach is wrong or suboptimal, a **hint node** nudges you — without revealing the technique or ground truth.
5. You keep refining your approach until you either solve it optimally, or explicitly give up (in which case the answer is revealed).
6. Every session is logged with full observability data: latency per LLM call, token usage, per-turn accuracy scoring, and a final performance tier.

---

## Architecture

Built as a state graph using **LangGraph**, not a chain or a single-shot prompt — this is a genuine multi-step, stateful agent with conditional branching, not a simple RAG-style pipeline.

```
present_problem
      │
      ▼
evaluate_approach ──(optimal_and_correct)──► log_session ──► END
      │
      ├──(user_gave_up)──► reveal_and_log ──► END
      │
      └──(wrong_direction / correct_suboptimal)──► generate_hint
                                                          │
                                                          ▼
                                                  (loops back to evaluate_approach
                                                   after the next user response)
```

### Key design decision: judge/actor separation

The system deliberately splits "scoring" from "conversing" into two separate LLM calls with different information access:

- **`evaluate_approach` (the judge)** — the only node with access to the ground-truth approach and complexity. It scores the user's latest input and produces internal `gap_reasoning` (never shown to the user).
- **`generate_hint` (the actor)** — only ever sees the judge's `gap_reasoning`, never the raw ground truth. This is an information firewall: even if this node's prompt were compromised or mishandled, it structurally cannot leak the answer, because it never has access to it.

This mirrors a real pattern used in RLHF-style reward modeling (a judge/reward model separate from the policy/actor generating output) and was a deliberate architectural choice, not an accident of how the code evolved.

### Observability

Every LLM-calling node is wrapped with a `@track_llm_call` decorator that records wall-clock latency per call. Token usage is captured at the call site (since only the raw API response object exposes `usage_metadata`, not something a generic wrapper can see). All of this — plus per-turn accuracy scores, hint counts, and timestamps — is persisted to disk as JSON after every session.

---

## Project structure

```
dsa-prep-agent/
├── app.py                  # CLI entry point — problem selection + session loop
├── analytics.py            # Aggregates all saved sessions into a performance report
├── test_agent.py           # Automated test suite (scripted sessions, no manual typing)
├── core/
│   ├── state.py             # DSAPrepState schema (TypedDict)
│   ├── nodes.py             # present_problem, evaluate_approach, generate_hint, log_session, reveal_and_log
│   ├── routes.py            # Conditional routing logic
│   ├── observability.py      # Latency-tracking decorator
│   └── persistence.py        # Session -> JSON persistence
├── problems/
│   └── problem_bank.json     # Curated problems with ground-truth approach + complexity
└── session_audits/           # Auto-generated session logs (created at runtime)
```

---

## Setup & running

```bash
python -m venv venv
source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install langgraph langchain-groq pydantic python-dotenv --break-system-packages
```

Create a `.env` file in the project root:
```
GROQ_API_KEY=your_key_here
```

Run a session:
```bash
python app.py
```

You'll be asked to either pick a problem from the bank or get a random one. Describe your approach in plain English — the agent takes it from there.

Run analytics across all past sessions:
```bash
python analytics.py
```

Run the automated test suite (scripted sessions, checks routing/scoring logic — no manual typing required):
```bash
python test_agent.py
```

---

## Sample session output

```
Agent: The problem is to determine whether a given string is a palindrome...
You: first i would clean the input, then use two pointers moving inward,
     skipping non-alphanumeric characters and comparing case-insensitively.
Agent: Correct and optimal! Great job.

--- Session Summary ---
Outcome: solved
Tier: Sharp
Hints used: 1
Total time: 415.7s
Avg agent latency: 1.77s
Accuracy trend: ['correct_suboptimal', 'optimal_and_correct']
```

---

## Testing

`test_agent.py` runs scripted (non-interactive) sessions against every problem in the bank, checking three behaviors per problem:
1. A correct, complete answer reaches `solved` immediately.
2. An explicit "give up" request triggers `reveal_and_log` and reveals the answer.
3. An earnest but suboptimal answer (e.g., brute force) gets scored `wrong_direction` or `correct_suboptimal`, not solved or given-up.

Currently verified across **6 problems spanning 5 distinct patterns** (hash map, sliding window, two-pointer, binary search, tree DFS), all passing.

**Honesty note:** the "correct answer" test currently feeds the judge its own ground-truth text back to itself — it's a smoke test for pipeline mechanics (does the scoring/routing not crash, does it classify correctly), not a test of grading nuance against arbitrarily-worded human answers. That nuance is only verified through real manual sessions (see sample output above).

---

## Known limitations

- **Problem bank doesn't scale to arbitrary/novel problems.** Ground truth is currently hand-curated ahead of time. A production version would need either (a) a much larger curated bank of known problems, or (b) an LLM-generated ground-truth step for novel problems — with lower confidence than curated entries, since the LLM could itself be wrong or suboptimal.
- **Token usage isn't captured for the judge node.** `evaluate_approach` uses `with_structured_output()`, which doesn't expose `usage_metadata` the same way a raw `.invoke()` call does — currently logged as 0 rather than faked.
- **No rollback/checkpoint recovery.** If the process crashes mid-session, that session's data isn't persisted (only completed sessions are saved).
- **Judge scoring is inherently a bit fuzzy at the edges.** LLM-as-judge systems have real classification ambiguity — e.g., a nonsensical non-answer can plausibly be scored as "gave up" rather than "wrong direction," since the two are genuinely close in meaning. This is a known property of LLM-as-judge design, not a bug.

---

## Lessons learned

The core technical lesson from this build: **separating "who decides" from "who speaks" is the single most important agent design decision here** — not the choice of framework, not the prompt wording. Once ground truth is isolated to one node and never touched by the user-facing conversational node, an entire category of failure (accidental answer leakage) becomes structurally impossible rather than something you have to keep testing for. This judge/actor pattern is reusable well beyond DSA prep — anywhere an agent needs to evaluate against a private reference (fraud scoring, content moderation, grading) without exposing that reference to the user-facing side.

A second lesson: **conditional routing based on structured LLM output** (rather than fixed sequential steps) is what actually makes something an "agent" rather than a pipeline — the graph's shape changes at runtime based on what the judge decides, not just what step comes next in a fixed order.

Third, smaller lesson: **LLM-as-judge evaluation is not deterministic ground truth** — during testing, an ambiguous non-answer was classified as "gave up" instead of "wrong direction," which on reflection was a reasonable judgment call by the model, not a bug. Building eval systems means designing for this fuzziness, not assuming a single correct label always exists.

---

## Future improvements

- **Scale the problem bank** via a hybrid approach: curated bank for common patterns, LLM-generated ground truth (clearly flagged as lower-confidence) for novel user-submitted problems.
- **Fix token tracking for structured-output calls** by accessing the raw response object before/alongside parsing, rather than defaulting to 0.
- **Add a "consistency check" pass** — re-score the same user answer 2-3 times to measure judge scoring variance, directly extending the observability story.
- **Wrap this agent as an MCP tool server**, so it can be invoked from Claude Desktop/Code directly instead of only via CLI — mirrors the same MCP work being done on the Askify project, and would let both projects compose.
- **Add a lightweight web UI** (even a single-page Flask/FastAPI view) so sessions and analytics are viewable without a terminal.
- **Persist mid-session state**, not just completed sessions, so a crash or early exit doesn't lose partial data.