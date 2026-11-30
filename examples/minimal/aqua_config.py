"""Optional AQuA configuration for the minimal example.

These values mostly match AQuA's defaults; they are written out here so the
example is explicit about paths and offline behavior.
"""

from aqua.config import JudgeConfig, Thresholds

CASES_PATH = "tests/data/golden_anchor.json"
REPORT_DIR = "reports"

# Keep the example deterministic and free of external services.
JUDGE = JudgeConfig(enabled=False)
THRESHOLDS = Thresholds()
