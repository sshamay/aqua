import json
from pathlib import Path

import pytest


_ROOT = Path(__file__).resolve().parents[1]
_SHIPPED_EXAMPLE_FILES = (
    "src/aqua/sample_golden_anchor.json",
    "src/aqua/aqua_config.example.py",
    "src/aqua/dashboard.py",
    "src/aqua/evaluation.py",
    "src/aqua/tracing.py",
    "examples/minimal/tests/data/golden_anchor.json",
    "examples/minimal/aqua_config.py",
)
_DOMAIN_SPECIFIC_TERMS = (
    "geonames",
    "earthquake",
    "weather",
    "seattle",
    "sacramento",
    "denver",
)


@pytest.mark.unit
def test_shipped_example_files_are_project_agnostic():
    for name in _SHIPPED_EXAMPLE_FILES:
        path = _ROOT / name
        text = path.read_text(encoding="utf-8").lower()
        for term in _DOMAIN_SPECIFIC_TERMS:
            assert term not in text, f"{name} contains domain-specific term {term!r}"


@pytest.mark.unit
def test_sample_golden_anchor_file_is_valid_json():
    path = _ROOT / "src" / "aqua" / "sample_golden_anchor.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    assert cases
    assert all("case_id" in case and "user_input" in case for case in cases)
