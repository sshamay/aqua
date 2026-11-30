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

extract = _example_config.hallucination_extractor
FETCHED = {"lookup_order": {"status": "shipped"}}


@pytest.mark.unit
def test_example_config_matches_shipped_template_structure():
    assert _example_config.CASES_PATH == _template_config.CASES_PATH
    assert _example_config.DATA_DIR == _template_config.DATA_DIR
    assert _example_config.REPORT_DIR == _template_config.REPORT_DIR
    assert _example_config.THRESHOLDS == _template_config.THRESHOLDS
    assert _example_config.JUDGE == _template_config.JUDGE


@pytest.mark.unit
def test_example_extractor_accepts_direct_status():
    assert extract("Your order A-123 has already shipped.", FETCHED) == []


@pytest.mark.unit
def test_example_extractor_accepts_status_paraphrase():
    assert extract("Good news, it is on its way.", FETCHED) == []


@pytest.mark.unit
def test_example_extractor_rejects_wrong_status():
    issues = extract("Order A-123 has been delivered.", FETCHED)
    assert issues and "delivered" in issues[0]


@pytest.mark.unit
def test_example_extractor_rejects_negated_fetched_status():
    issues = extract("Your order has not shipped.", FETCHED)
    assert issues and "not shipped" in issues[0]


@pytest.mark.unit
def test_example_extractor_accepts_negation_of_other_status():
    assert extract("Your order has not been delivered.", FETCHED) == []


@pytest.mark.unit
def test_example_extractor_rejects_mixed_status_claims():
    issues = extract("Your order has shipped and been delivered.", FETCHED)
    assert issues and "delivered" in issues[0]


@pytest.mark.unit
def test_example_extractor_does_not_depend_on_endpoint_name():
    other_endpoint = {"order_lookup": {"status": "shipped"}}
    assert extract("Order A-123 has already shipped.", other_endpoint) == []
    assert extract("Order A-123 has been delivered.", other_endpoint)


@pytest.mark.unit
def test_example_extractor_leaves_missing_claims_to_other_gates():
    # Coverage/completeness is not a hallucination: agent_logic, content_rules,
    # and execution_path handle those gates.
    assert extract("Thanks for reaching out.", FETCHED) == []
    assert extract("User did not order that at all.", FETCHED) == []
