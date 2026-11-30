import pytest


class TraceCollector:
    """Minimal trace collector exposing what AQuA consumes."""

    def __init__(self):
        self._trace_logs = {}

    def record(self, *, executed_tools, executed_tool_calls,
               retrieved_context, tool_outputs):
        self._trace_logs = {
            "executed_tools": list(executed_tools),
            "executed_tool_calls": list(executed_tool_calls),
            "retrieved_context": list(retrieved_context),
            "tool_outputs": dict(tool_outputs),
        }

    def get_trace_logs(self):
        return dict(self._trace_logs)


class ExampleAssistant:
    """Canned order-status assistant: offline, deterministic, instrumented."""

    def __init__(self):
        self.trace_collector = TraceCollector()

    def process_user_query(self, user_input):
        if user_input != "What is the status of order A-123?":
            raise ValueError(f"Unexpected example input: {user_input!r}")

        self.trace_collector.record(
            executed_tools=["lookup_order"],
            executed_tool_calls=[
                {"name": "lookup_order", "parameters": {"order_id": "A-123"}}
            ],
            retrieved_context=["order-A-123-status"],
            tool_outputs={"lookup_order": {"status": "shipped"}},
        )
        return "Order A-123 is shipped."


@pytest.fixture
def ai_assistant():
    return ExampleAssistant()
