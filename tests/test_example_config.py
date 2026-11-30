import importlib.util
from pathlib import Path

import pytest


_CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "minimal"
    / "aqua_config.py"
)
_spec = importlib.util.spec_from_file_location("minimal_example_config", _CONFIG_PATH)
_example_config = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_example_config)

extract = _example_config.hallucination_extractor
FETCHED = {"lookup_order": {"status": "shipped"}}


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
