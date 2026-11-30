# Minimal AQuA example

This is a tiny, self-contained project that shows AQuA end to end without a real
AI service. It uses a deterministic stand-in assistant, one golden-anchor case,
and no network access or API keys.

This is the **runnable one-case example**. For a broader reference catalog that
shows the case schema and the major gates, see
[`src/aqua/sample_golden_anchor.json`](../../src/aqua/sample_golden_anchor.json).

## Run it

From this directory:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
pytest
```

Expected result:

```text
tests/test_golden_anchor.py::test_golden_anchor_case[ORDER-001] PASSED
1 passed in 0.xxs
```

AQuA writes run artifacts to `reports/`:

```text
reports/latest.json
reports/history.jsonl
reports/dashboard.html
```

## What is in here

| File | Purpose |
|---|---|
| `aqua_config.py` | Shipped template with only the hallucination extractor adapted |
| `tests/conftest.py` | Only the required `ai_assistant` fixture |
| `tests/example_assistant.py` | Demo stub agent and trace collector |
| `tests/data/golden_anchor.json` | One case checking order id, tools, trace evidence, factual consistency |
| `tests/test_golden_anchor.py` | Thin pytest entry point using AQuA's runner |
| `requirements.txt` | Installs pytest and this repository's AQuA package |

This example deliberately avoids asserting one exact sentence. It checks that
the reply mentions the order id, the right tool was called with the right
parameter, the right document was retrieved, and the status claim in the reply
matches `tool_outputs`.

`aqua_config.py` is the shipped template from
`src/aqua/aqua_config.example.py` with only the final section adapted. Paths,
thresholds, and judge settings are unchanged; the judge is disabled, and the
hallucination extractor is this project's own definition of a contradiction.

The extractor recognizes `shipped`, `delivered`, `processing`, `pending`, and
`cancelled`, plus paraphrases like `"on its way"` and `"being prepared"`. It
flags a status that contradicts the fetched `status` value, a negated true claim
such as `"not shipped"` when the fetch says `shipped`, and mixed claims where
one of the statuses is wrong. It does not check tool invocation — `agent_logic`
already does that — and missing status claims are handled by the
keyword/tool/document gates.

## Adapting it

1. Replace `tests/example_assistant.py` with your own adapter. The only fixture
   you need in `tests/conftest.py` is `ai_assistant`, and the object it returns
   must expose `process_user_query(user_input)` and
   `trace_collector.get_trace_logs()`.
2. Edit `tests/data/golden_anchor.json` with your own scenarios. Prefer
   keywords, tool calls, and retrieved evidence over exact reply sentences.
3. Keep `retrieved_context` as a list. `required_documents` are matched by exact
   membership.
4. Replace `_STATUS_WORDS` and `_STATUS_PHRASES` in `aqua_config.py` with the
   factual claims your own domain needs to check.

The LLM judge is disabled in `aqua_config.py`, so the run stays deterministic;
the hallucination extractor is enabled and passes because the reply’s status
claim matches the fetched order status. See the root
[README](../../README.md) for the full config reference.
