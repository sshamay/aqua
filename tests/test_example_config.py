import importlib.util
from pathlib import Path

import pytest


_ROOT = Path(__file__).resolve().parents[1]
_EXAMPLE_PATH = _ROOT / "examples" / "minimal" / "aqua_config.py"
_TEMPLATE_PATH = _ROOT / "src" / "aqua" / "aqua_config.example.py"


def _load_config(path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_example_config = _load_config(_EXAMPLE_PATH, "minimal_example_config")
_template_config = _load_config(_TEMPLATE_PATH, "shipped_template_config")


@pytest.mark.unit
def test_example_config_matches_shipped_template_structure():
    assert _example_config.CASES_PATH == _template_config.CASES_PATH
    assert _example_config.DATA_DIR == _template_config.DATA_DIR
    assert _example_config.REPORT_DIR == _template_config.REPORT_DIR
    assert _example_config.THRESHOLDS == _template_config.THRESHOLDS
    assert _example_config.JUDGE == _template_config.JUDGE


@pytest.mark.unit
def test_example_config_leaves_optional_hallucination_gate_disabled():
    assert getattr(_example_config, "hallucination_extractor", None) is None
