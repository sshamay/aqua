"""AQuA host configuration for the minimal example.

This file demonstrates the four kinds of settings AQuA reads from a host
project: paths, thresholds, LLM-judge settings, and a project-defined
hallucination extractor. The judge stays disabled so the example is offline and
deterministic.
"""

import re

from aqua.config import JudgeConfig, Thresholds

# ---------------------------------------------------------------------------
# 1. Paths
# ---------------------------------------------------------------------------
CASES_PATH = "tests/data/golden_anchor.json"
DATA_DIR = "tests/data"
REPORT_DIR = "reports"

# ---------------------------------------------------------------------------
# 2. Evaluation thresholds
# ---------------------------------------------------------------------------
THRESHOLDS = Thresholds(
    expected_outcome_semantic=0.6,  # P5 semantic similarity gate (0..1)
    llm_judge_pass=0.3,             # minimum P6 judge score to pass (0..1)
    default_case=0.9,               # aggregate score required for RELEASE
)

# ---------------------------------------------------------------------------
# 3. LLM-as-a-judge (disabled here; see AQUA_JUDGE_* env vars)
# ---------------------------------------------------------------------------
JUDGE = JudgeConfig(
    enabled=False,
    provider="ollama",       # openai_compatible|openai|aihorde|ollama
    model="llama3.2:3b",     # required if enabled
    base_url=None,           # None = provider default
    api_key=None,            # None = provider default
    timeout=60.0,
    rubric="groundedness_and_completeness",
    debug=False,
    system_prompt=None,
    max_tokens=256,
    max_attempts=3,
)

# ---------------------------------------------------------------------------
# 4. Project-defined hallucination gate
# ---------------------------------------------------------------------------
# Called as hallucination_extractor(ai_output, tool_outputs). Like the shipped
# aqua_config.example.py template, this only reports contradictions between the
# reply and fetched data. It does NOT check that a tool was called - that is
# the agent_logic gate's job. Return [] when there is no contradiction; a
# missing claim is a coverage/completeness concern for the other gates.
_STATUS_WORDS = ("shipped", "delivered", "processing", "pending", "cancelled")
_STATUS_PHRASES = {
    "on its way": "shipped",
    "in transit": "shipped",
    "being prepared": "processing",
}


def hallucination_extractor(ai_output, tool_outputs):
    text = (ai_output or "").lower()
    claimed = {word for word in _STATUS_WORDS if re.search(rf"\b{word}\b", text)}
    for phrase, canonical in _STATUS_PHRASES.items():
        if phrase in text:
            claimed.add(canonical)

    issues = []
    for endpoint, data in (tool_outputs or {}).items():
        if not isinstance(data, dict):
            continue
        actual = data.get("status")
        if actual is None or not claimed:
            continue
        if str(actual).lower() not in claimed:
            issues.append(
                f"{endpoint}: claimed status {sorted(claimed)} != fetched {actual!r}"
            )
    return issues
