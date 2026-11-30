# AQuA — Golden Anchor Quality Gates

A portable, project-agnostic quality-gating harness for AI assistants. This
repository implements the golden-anchor evaluation slice of the broader AQuA
architecture: it evaluates an AI assistant (the *system under test*) against a
set of JSON "golden anchor" cases, using deterministic quality gates plus an
optional LLM-as-a-judge, and produces KPI reports and an HTML dashboard.

For the broader architecture and rationale behind AQuA, see
[The AQuA Framework: Architecting Quality for AI Applications](https://medium.com/@shay.shamay/the-aqua-framework-architecting-quality-for-ai-applications-de61b533e406?sharedUserId=shay.shamay).

It ships as a pytest plugin, so once installed it auto-registers the harness in
any project. No host-project code or config leaks into the framework.

## Installation

Install `aqua` from its standalone repository. This keeps the framework separate
from any host project, lets `pip` manage dependencies, and avoids copying
framework code into your project.

### 1. Install into a host project (recommended)

```bash
pip install git+https://github.com/sshamay/aqua.git
```

This method is preferred because it:
* Installs `aqua` as a proper standalone library.
* Keeps your project structure clean (no extra framework folders to manage).
* Updates cleanly with: `pip install --upgrade git+https://github.com/sshamay/aqua.git`

### 2. Quick-and-dirty local folder install

If you want to vendor/copy `aqua` into a project, copy the **whole standalone
repository folder**, not just `src/aqua`, and install that folder with `pip`:

```bash
# Example: copy the repository into vendor/aqua
mkdir -p vendor
cp -R /path/to/aqua vendor/aqua

# Normal install
pip install ./vendor/aqua

# Or editable install, if you plan to modify the vendored copy
pip install -e ./vendor/aqua
```

Copying the whole folder preserves `pyproject.toml`, the pytest plugin entry
point, the `aqua` CLI, and package data such as `sample_golden_anchor.json` and
`aqua_config.example.py`.

Copying only `src/aqua` is not recommended: imports may work if that directory
is on `PYTHONPATH`, but the pytest plugin will not auto-register, the CLI will
not be installed, and dependencies will not be managed by `pip`.

### 3. Developer install

If you are contributing to `aqua` itself or want to run its internal test suite:

```bash
git clone https://github.com/sshamay/aqua.git
cd aqua
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

This installs the package in editable mode and adds the development
dependencies needed to run `aqua`'s own tests.

### 4. From PyPI, when published

Once the package is published under the confirmed PyPI name:

```bash
pip install aqua
```

Requires Python >= 3.9. Pytest is a peer dependency of the consuming project.

## Quick start

### 1. Create a golden-anchor cases file

Copy `sample_golden_anchor.json` from this package to your project (the pytest
plugin looks for `tests/data/golden_anchor.json` by default) and adapt it. The
sample ships inside the installed package:

```bash
python -c "import aqua, pathlib; print(pathlib.Path(aqua.__file__).parent / 'sample_golden_anchor.json')"
```

Every entry has the same schema:

| Field | Type | Meaning |
|-------|------|---------|
| `case_id` | `str` | Unique id used in pytest node ids, reports and the ledger |
| `scenario` | `str` | Human-readable description |
| `user_input` | `str` | Prompt sent to the assistant |
| `required_keywords` | `list[str]` | Substrings that must appear in the reply (`content_rules`) |
| `forbidden_keywords` | `list[str]` | Substrings that must NOT appear in the reply |
| `required_tools` | `list[{name, parameters}]` | Tools that must be called with these parameters (`agent_logic`) |
| `forbidden_tools` | `list[str]` | Tool names that must NOT be called |
| `expected_outcome` | `str` | Golden reference answer used by the semantic / judge layers |
| `threshold` | `float` | Aggregate confidence threshold (0..1) for this case; overrides `THRESHOLDS.default_case` for this case only |
| `simulated_output` | `str` (optional) | Overrides the assistant reply with a canned string so a case tests a specific behavior (e.g. a hallucination-demo injects a fabricated count). Only the reply is faked: `trace_logs` still come from the real agent run, so the hallucination gate can compare the fake reply's numbers against the actually-fetched data. Use it to exercise the evaluation machinery (hallucination gate, HITL path), not to test the agent's real behavior. |

### 2. Provide the SUT and adapter fixtures

In your project's `tests/conftest.py`, implement the host-contract fixtures.
Only `ai_assistant` is mandatory:

```python
import pytest

@pytest.fixture
def ai_assistant():
    """The system under test."""
    return MyAssistant()  # must expose process_user_query() and trace_collector
```

The SUT contract mirrors the framework's `TraceCollector`:
- `ai_assistant.process_user_query(user_input) -> result`
- `ai_assistant.trace_collector.get_trace_logs()` returns a dict with
  `executed_tools`, `executed_tool_calls` (`[{name, parameters}]`), and
  `tool_outputs` (raw fetched data, used by the hallucination gate).

### 2b. Optional: one-place host config (`aqua_config.py`)

The installed package supplies `aqua_config.example.py` as a template. It does
not create `aqua_config.py` in your project. Copy the template to your project
root only if you want to customize AQuA in one place:

```bash
python -c "import aqua, pathlib; print(pathlib.Path(aqua.__file__).parent / 'aqua_config.example.py')"
cp <that path> aqua_config.py
```

AQuA works without this file. When `aqua_config.py` is absent, the plugin uses
built-in defaults:

- cases file: `tests/data/golden_anchor.json`
- data dir: `tests/data`
- report dir: `reports`
- thresholds: framework defaults listed below
- LLM judge: disabled
- hallucination gate: disabled

The plugin loads `aqua_config.py` automatically from the pytest rootdir, or from
the path in `AQUA_CONFIG`. The file controls only framework configuration:

| Knob | What it controls | If omitted | Other override |
|------|------------------|------------|----------------|
| `CASES_PATH` | Golden-anchor cases JSON | `AQUA_CASES` env, then `tests/data/golden_anchor.json` | `--aqua-cases` CLI option |
| `DATA_DIR` | Raw data dir used by `load_cases()` | `AQUA_DATA_DIR` env, then `tests/data` | environment variable |
| `REPORT_DIR` | Run reports and dashboard dir | `AQUA_REPORT_DIR` env, then `reports` | environment variable |
| `THRESHOLDS` | Semantic, judge-pass, and aggregate case gates | framework defaults below | `aqua_thresholds` fixture |
| `JUDGE` | LLM judge provider/model/settings | `AQUA_JUDGE_*` env vars; judge disabled by default | `aqua_judge_config` fixture |
| `hallucination_extractor` | Project-defined rule for detecting contradictions between reply and fetched data | gate disabled | `aqua_hallucination_extractor` fixture |

Path knobs from `aqua_config.py` are applied only when the corresponding
`AQUA_*` environment variable is not already set. `JUDGE` from the config file
takes precedence over `AQUA_JUDGE_*` environment variables. Pytest fixtures in
your project's `conftest.py` can override any configuration knob.

#### Threshold fields

`THRESHOLDS = Thresholds(...)` controls these gate values:

| Field | Default | Meaning |
|-------|---------|---------|
| `expected_outcome_semantic` | `0.6` | Minimum semantic similarity for the cheap `expected_outcome` layer to pass without escalation |
| `llm_judge_pass` | `0.3` | Minimum judge score for the `llm_judge` check to pass |
| `default_case` | `0.9` | Aggregate confidence required for a case to pass when that case JSON has no `threshold` |

A case's own `threshold` field overrides only `THRESHOLDS.default_case` for
that case. It does not override `expected_outcome_semantic` or
`llm_judge_pass`. Without `aqua_config.py`, these three thresholds stay at the
defaults above unless you override the `aqua_thresholds` fixture in
`conftest.py`.

This table is the **complete** configuration surface — every tunable knob.
Two things deliberately stay **outside** the file because they are code/data,
not configuration: the SUT itself (`ai_assistant` fixture in
`tests/conftest.py`) and the golden-anchor cases JSON.

### 3. Write the golden-anchor test file

A single thin test that the plugin parametrizes over your cases file:

```python
import pytest
from aqua.golden_anchor import assert_golden_anchor, run_golden_anchor_case

pytestmark = pytest.mark.ai_assistant


def test_golden_anchor_case(ai_assistant, aqua_evaluators_class, run_ledger, case_and_id):
    eval_result, ai_output = run_golden_anchor_case(
        ai_assistant, aqua_evaluators_class, run_ledger, case_and_id)
    assert_golden_anchor(eval_result, ai_output)
```

`run_golden_anchor_case` runs the assistant, evaluates it, and records the
outcome in the session ledger; `assert_golden_anchor` fails the test on
evaluation failure (and skips when the case has no coverage).

### 4. Run

```bash
# Default cases file: $AQUA_CASES or tests/data/golden_anchor.json
pytest tests/ai_assistant/test_golden_anchor_eval.py

# Point at a different cases file
pytest --aqua-cases path/to/cases.json

# Run a single case
pytest -k "GA-001"
```

The plugin generates one pytest case per JSON entry (`case_and_id`
parametrization), and at the end of the session writes the KPI run report
(`reports/aqua_run_<timestamp>.json`, `reports/latest.json`,
`reports/history.jsonl`) and renders `reports/dashboard.html`.

## Judge configuration

The judge is disabled by default, keeping the suite offline and deterministic.
Configure it in `aqua_config.py` as `JUDGE = JudgeConfig(...)` (see the
template), or via `AQUA_JUDGE_*` env vars, or by overriding the
`aqua_judge_config` fixture. The precedence is: host `aqua_config.JUDGE` >
env vars > framework defaults.

| Env var | Default | Meaning |
|---------|---------|---------|
| `AQUA_JUDGE_ENABLED` | `false` | Master switch |
| `AQUA_JUDGE_PROVIDER` | `openai_compatible` | `openai_compatible`, `openai`, `aihorde`, or `ollama` |
| `AQUA_JUDGE_MODEL` | *(none)* | Model name (required) |
| `AQUA_JUDGE_BASE_URL` | *(provider default)* | OpenAI-compatible base URL |
| `AQUA_JUDGE_API_KEY` | *(provider default)* | Bearer API key |
| `AQUA_JUDGE_TIMEOUT` | `60` | HTTP timeout seconds |
| `AQUA_JUDGE_RUBRIC` | `groundedness_and_completeness` | Rubric injected into the judge prompt |
| `AQUA_JUDGE_DEBUG` | `false` | Attach raw judge output (`raw`) to verdicts |
| `AQUA_JUDGE_SYSTEM_PROMPT` | *(framework default)* | Override the judge's system prompt (project-specific scoring instructions) |
| `AQUA_JUDGE_MAX_TOKENS` | `256` | Cap on judge model output tokens |
| `AQUA_JUDGE_MAX_ATTEMPTS` | `3` | Retries on transport errors / unparseable verdicts |

`JudgeConfig` fields map 1:1 to these env vars (`enabled`, `provider`, `model`,
`base_url`, `api_key`, `timeout`, `rubric`, `debug`, `system_prompt`,
`max_tokens`, `max_attempts`).

Provider defaults for `base_url` / `api_key` (only the model is always required):

| Provider | Base URL | API key |
|----------|----------|---------|
| `openai_compatible` | *(required)* | *(required)* |
| `openai` | `https://api.openai.com/v1` | *(required)* |
| `aihorde` | `https://oai.aihorde.net/v1` | `0000000000` (anonymous) |
| `ollama` | `http://localhost:11434/v1` | `ollama` |

The judge talks to any OpenAI-compatible `/chat/completions` endpoint. When it
is disabled or underconfigured, the evaluators fail closed (semantic similarity
fallback only). Unknown provider names raise `ValueError` instead of silently
disabling the judge.

## Thresholds

Evaluation gates are tuned with `aqua.config.Thresholds` (set `THRESHOLDS` in
your `aqua_config.py`; the `aqua_thresholds` fixture applies them). Defaults:

| Threshold | Default | Meaning |
|-----------|---------|---------|
| `expected_outcome_semantic` | `0.6` | Cosine similarity needed for the cheap semantic layer (P5) to pass without escalation |
| `llm_judge_pass` | `0.3` | Minimum P6 judge score for the `llm_judge` check to pass |
| `default_case` | `0.9` | Aggregate confidence below which a case fails / escalates to HITL (used when the case JSON has no `threshold`) |

A case's own `threshold` field overrides `default_case` for that case.

## Hallucination gate

AQuA does not decide what counts as a hallucination for your project. If you
want the `hallucination_check` gate to run, define `hallucination_extractor`
in your project's `aqua_config.py`. If you omit it, the gate is disabled.

The function is called as:

```python
def hallucination_extractor(ai_output, tool_outputs) -> list[str]:
    # ai_output     = the assistant's reply text (string)
    # tool_outputs  = raw data the trace recorded from the fetchers, keyed by endpoint
    # return [] when the reply is consistent with the fetched data
    # return a non-empty list of mismatch descriptions when it is not
```

- Return `[]` → the gate PASSES (no contradictions).
- Return a non-empty list → the gate FAILS with those exact mismatches in the report.
- Return `None` or omit the function → the gate is disabled.

The example config ships a runnable sample number-claim checker. For example,
with `tool_outputs={"records": [r1, r2, r3]}` and a reply `"Found 50 records"`,
it returns:

```python
["50 records != fetched 3"]
```

which makes `hallucination_check` FAIL. The gate runs only when a
`hallucination_extractor` is configured and `tool_outputs` is non-empty.

## Reports & CLI

Reports land in `$AQUA_REPORT_DIR` (default `reports/`). The `aqua` CLI
regenerates them from an existing run without re-running tests:

```bash
aqua report               # print KPIs from reports/latest.json
aqua report --run <path>  # print KPIs from a specific run JSON
aqua dashboard            # render reports/dashboard.html
```

## Framework layout

```
aqua/
├── pyproject.toml            # package config (pytest11 entry point, aqua CLI)
├── README.md
├── src/aqua/
│   ├── __init__.py
│   ├── config.py             # JudgeConfig + AQUA_JUDGE_* env reading
│   ├── evaluation.py         # AQuAEvaluators (quality gates + run_case)
│   ├── golden_anchor.py      # run_golden_anchor_case / assert_golden_anchor
│   ├── judge.py              # LLM-as-a-judge client + build_llm_judge
│   ├── loaders.py            # load_cases (AQUA_DATA_DIR)
│   ├── plugin.py             # pytest plugin (host config, parametrization, ledger, reports)
│   ├── reporting.py          # AQuARunLedger (KPIs, run reports, history)
│   ├── tracing.py            # TraceCollector contract
│   ├── dashboard.py          # HTML dashboard renderer
│   ├── cli.py                # `aqua report` / `aqua dashboard`
│   ├── aqua_config.example.py    # annotated host-config template -> copy to project root
│   └── sample_golden_anchor.json # copy into your project
└── tests/                    # framework's own unit tests
```

## Scaling to Multiple Agents

`aqua` is architected to support complex, multi-agent ecosystems without any changes to the core framework. It leverages `pytest`'s built-in dependency injection to run evaluation suites across multiple agent implementations.

Instead of writing separate tests for each agent, you can parameterize the `ai_assistant` fixture in your host project's `conftest.py`.

### Example: Injecting Multiple Agents

If your project has a `WeatherAgent` and a `FinanceAgent`, you can bridge them into `aqua` like this:

```python
# In your host project's tests/conftest.py
import pytest
from my_project.agents import WeatherAgent, FinanceAgent

@pytest.fixture(params=["weather", "finance"])
def ai_assistant(request):
    """
    The 'Contract' Bridge:
    Maps pytest parameters to your specific agent instances.
    """
    if request.param == "weather":
        return WeatherAgent()
    elif request.param == "finance":
        return FinanceAgent()
    raise ValueError(f"Unsupported agent: {request.param}")
```

When you run `pytest`, `aqua` will automatically execute your entire golden-anchor suite once for the Weather Agent and once for the Finance Agent, providing separate, clear pass/fail reports for each.


