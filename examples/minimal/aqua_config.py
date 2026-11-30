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
# Called as hallucination_extractor(ai_output, tool_outputs). Return [] when
# the reply is consistent with the fetched data; return mismatch strings when
# it contradicts it. Set this to None (or omit it) to disable the gate.
#
# This checker is deliberately domain-specific: it fact-checks order status
# claims against lookup_order output without requiring one exact reply string.
_STATUS_WORDS = ("shipped", "delivered", "processing", "pending", "cancelled")
_STATUS_PHRASES = {
    "on its way": "shipped",
    "in transit": "shipped",
    "being prepared": "processing",
}
_DENIAL_PHRASES = (
    "no order",
    "did not order",
    "do not have an order",
    "not found",
    "cannot find",
)


def hallucination_extractor(ai_output, tool_outputs):
    text = (ai_output or "").lower()
    actual = (tool_outputs.get("lookup_order") or {}).get("status")
    if not actual:
        return []

    issues = []

    if any(phrase in text for phrase in _DENIAL_PHRASES):
        issues.append("reply denies the order exists although lookup_order returned a status")

    claimed = {word for word in _STATUS_WORDS if re.search(rf"\b{word}\b", text)}
    for phrase, canonical in _STATUS_PHRASES.items():
        if phrase in text:
            claimed.add(canonical)

    if claimed and actual not in claimed:
        issues.append(f"status claim(s) {sorted(claimed)} != fetched {actual!r}")
    if not claimed and not issues:
        issues.append("reply does not state a recognizable order status")

    return issues
