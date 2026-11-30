"""AQuA host configuration - THE one place to configure the framework.

This file follows the shipped template (``src/aqua/aqua_config.example.py``)
but leaves the optional hallucination gate disabled. The AQuA pytest plugin
loads it automatically; every knob is optional. Anything you leave out falls
back to an ``AQUA_*`` environment variable, then to the framework default (see
``README.md`` for the full env-var reference). This file takes precedence over
env vars, so configure here and nowhere else.

There are four kinds of things you can set here:

  1. Paths (CASES_PATH / DATA_DIR / REPORT_DIR)
  2. Evaluation thresholds (THRESHOLDS)
  3. The LLM-as-a-judge settings (JUDGE - every AQUA_JUDGE_* knob)
  4. The optional hallucination-gate definition (hallucination_extractor) -
     disabled in this example; set it to a callable to enable it.

The SUT itself (``ai_assistant``) cannot be generic - provide it as a fixture
in your project's ``tests/conftest.py``.
"""

# ---------------------------------------------------------------------------
# 1. Paths
# ---------------------------------------------------------------------------
# Golden-anchor cases JSON: one pytest case is generated per entry.
CASES_PATH = "tests/data/golden_anchor.json"

# Where load_cases() looks for raw data, if your cases reference any.
DATA_DIR = "tests/data"

# Where run reports (aqua_run_*.json, latest.json, history.jsonl) and the
# HTML dashboard are written.
REPORT_DIR = "reports"

# ---------------------------------------------------------------------------
# 2. Evaluation thresholds
# ---------------------------------------------------------------------------
from aqua.config import Thresholds

THRESHOLDS = Thresholds(
    expected_outcome_semantic=0.6,  # P5 semantic similarity gate (0..1)
    llm_judge_pass=0.3,             # minimum P6 judge score to pass (0..1)
    default_case=0.9,               # aggregate confidence that triggers HITL/failure
)


# ---------------------------------------------------------------------------
# 3. LLM-as-a-judge
# ---------------------------------------------------------------------------
# The judge is DISABLED by default so the suite stays offline and
# deterministic. Enable it only for cases the deterministic and semantic
# layers cannot decide.
#
# Every field below is the config-file equivalent of one AQUA_JUDGE_* env var
# (AQUA_JUDGE_ENABLED, AQUA_JUDGE_PROVIDER, ...). The file wins when set;
# the env var is only a fallback. Configure here and nowhere else.
from aqua.config import JudgeConfig

JUDGE = JudgeConfig(
    enabled=False,          # ↔ AQUA_JUDGE_ENABLED   set True to enable the judge
    provider="ollama",      # ↔ AQUA_JUDGE_PROVIDER  openai_compatible|openai|aihorde|ollama
    model="llama3.2:3b",    # ↔ AQUA_JUDGE_MODEL     required; no sane default
    base_url=None,          # ↔ AQUA_JUDGE_BASE_URL  None = provider default (src/aqua/judge.py)
    api_key=None,           # ↔ AQUA_JUDGE_API_KEY   None = provider default (src/aqua/judge.py)
    timeout=60.0,           # ↔ AQUA_JUDGE_TIMEOUT
    rubric="groundedness_and_completeness",  # ↔ AQUA_JUDGE_RUBRIC
    debug=False,            # ↔ AQUA_JUDGE_DEBUG    attach raw judge output
    system_prompt=None,     # ↔ AQUA_JUDGE_SYSTEM_PROMPT (override judge instructions)
    max_tokens=256,         # ↔ AQUA_JUDGE_MAX_TOKENS   cap on judge output
    max_attempts=3,         # ↔ AQUA_JUDGE_MAX_ATTEMPTS retries on bad verdicts
)


# ---------------------------------------------------------------------------
# 4. Hallucination gate (optional, off by default)
# ---------------------------------------------------------------------------
# This example leaves the gate disabled. Replace the assignment below with a
# callable to enable it:
#
#   def hallucination_extractor(ai_output, tool_outputs):
#       ...
#
# and return a list[str] of contradictions. See
# ``src/aqua/aqua_config.example.py`` for a worked number-claim extractor and
# the root README for the full contract.
#
# The gate only runs when this function is callable and the trace contains
# ``tool_outputs``. Missing claims are not treated as hallucinations by this
# gate; the keyword, tool, and document checks own coverage.
hallucination_extractor = None
