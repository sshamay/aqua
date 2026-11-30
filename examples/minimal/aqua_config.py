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
# Called as hallucination_extractor(ai_output, tool_outputs). Return [] for a
# consistent reply; return mismatch strings when the reply contradicts fetched
# data. Set this to None (or omit it) to disable the gate.
_STATUS_CLAIM = re.compile(r"\bstatus\b[^.]*\bis\s+([A-Za-z]+)\b", re.IGNORECASE)


def hallucination_extractor(ai_output, tool_outputs):
    match = _STATUS_CLAIM.search(ai_output or "")
    if not match:
        return []

    actual = (tool_outputs.get("lookup_order") or {}).get("status")
    if actual and match.group(1).lower() != str(actual).lower():
        return [f"claimed status {match.group(1)!r} != fetched {actual!r}"]
    return []
