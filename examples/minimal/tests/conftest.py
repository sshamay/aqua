import pytest

from example_assistant import ExampleAssistant


@pytest.fixture
def ai_assistant():
    return ExampleAssistant()
