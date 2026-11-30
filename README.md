# AQuA — Golden Anchor Testing for AI Applications

**A lightweight, reusable pytest framework for evaluating AI agent behavior against golden-anchor test cases.**

AQuA helps you check whether an AI agent continues to behave as expected as prompts, models, tools, retrieval, and application code change. It combines straightforward deterministic checks with optional semantic evaluation and an optional LLM judge.

This repository contains the **Golden Anchor testing component of the broader AQuA quality-engineering framework**—not the complete AQuA architecture.

> **In short:** define representative AI scenarios and expected behavior, connect your AI agent to AQuA, run them with pytest, and review the resulting test outcomes and reports.

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Setup checklist](#setup-checklist)
- [Evaluation checks](#evaluation-checks)
- [Tracing & execution evidence](#tracing--execution-evidence)
- [Install](#install)
- [Use it in your project](#use-it-in-your-project)
- [Golden-anchor case format](#golden-anchor-case-format)
- [Optional configuration](#optional-configuration)
- [Results and quality gates](#results-and-quality-gates)
- [Reports](#reports)
- [CI/CD integration](#cicd-integration)
- [Using AQuA with multiple AI agents](#using-aqua-with-multiple-ai-agents)
- [What this project is—and isn't](#what-this-project-isand-isnt)
- [Limitations and known issues](#limitations-and-known-issues)
- [Further reading](#further-reading)

## What it does

AI outputs can change between runs, even when the application code hasn't. A golden-anchor suite provides a set of known, meaningful scenarios that you can repeatedly run to detect regressions and evaluate whether behavior still meets expectations.

With this project you can:

- **Pin expected behavior:** maintain a JSON dataset of important prompts and evaluation expectations.
- **Check the response:** evaluate the assistant's output against enabled checks.
- **Check how the assistant acted:** validate tool calls, their parameters, and retrieved documents when trace data is available.
- **Choose the evaluation depth:** begin with deterministic checks; add semantic comparison or an LLM judge when needed.
- **Gate tests in pytest:** each golden-anchor scenario becomes a pytest case with a pass/fail outcome.
- **Review results:** produce run KPIs, JSON reports, run history, and an HTML dashboard.

AQuA is designed to plug into the host project rather than require the host to copy or maintain the framework's implementation.

## How it works

```mermaid
flowchart TD
    A[Golden-anchor JSON cases] --> B[pytest + AQuA plugin]
    C[Your AI assistant] --> D[Run scenario]
    B --> D
    D --> E[Response + trace data]
    E --> F[Enabled evaluation checks]
    F --> G[Aggregate score + threshold]
    G --> H{Outcome}
    H -->|Meets threshold| I[RELEASE / pytest passes]
    H -->|Below threshold| J[ESCALATE_TO_HITL / pytest fails]
    F --> K[Run report + KPI history + dashboard]
```

For each case, AQuA:

1. Sends the case's `user_input` to your AI agent via `process_user_query()`.
2. Retrieves trace information from `trace_collector.get_trace_logs()`.
3. Runs the checks enabled by the case fields and by any optional project hooks.
4. Calculates the average of the numeric check scores.
5. Compares the result to the case-specific `threshold`, or the configured default.
6. Records the evaluation in the run ledger and reports.

The framework uses `PASSED` (`1.0`), `FAILED` (`0.0`), and `SKIPPED` (no score) check results. A missing evaluation/trace capability is not silently treated as a pass.

## Setup checklist

Use this as a quick map of what to add to your project. The links point to the
detailed sections below. File names are examples; the fixture names and object
contracts are what AQuA expects.

> You do not modify the installed `aqua` package. Everything below lives in the
> host project.

### Required for a minimal working suite

| # | What the user does | File / location | Required content | Details |
|---:|---|---|---|---|
| 1 | Install AQuA and pytest | `requirements.txt`, `pyproject.toml`, or venv | `pip install git+https://github.com/sshamay/aqua.git`; make sure `pytest` is installed | [Install](#install) |
| 2 | Create golden-anchor cases | Default: `tests/data/golden_anchor.json` | JSON list of cases with `case_id`, `user_input`, and enabled checks | [Golden-anchor case format](#golden-anchor-case-format), [Case fields](#case-fields) |
| 3 | Provide the `ai_assistant` fixture | `tests/conftest.py` | `@pytest.fixture def ai_assistant(): return MyAssistant()` | [Expose your AI agent](#2-expose-your-ai-agent-through-a-pytest-fixture) |
| 4 | Implement the assistant adapter | Example: `my_project/assistant.py` | Class with `process_user_query(user_input)` | [Expose your AI agent](#2-expose-your-ai-agent-through-a-pytest-fixture) |
| 5 | Expose a trace collector | Example: `my_project/tracing.py`, or inside `tests/conftest.py` | Object with `get_trace_logs()` returning `executed_tools`, `executed_tool_calls`, `tool_outputs`, and `retrieved_context` | [Tracing & execution evidence](#tracing--execution-evidence) |
| 6 | Add a golden-anchor pytest entry point | Any `test_*.py`, e.g. `tests/ai_assistant/test_golden_anchor_eval.py` | Thin test using `run_golden_anchor_case()` and `assert_golden_anchor()` | [Add the pytest test entry](#3-add-the-pytest-test-entry) |
| 7 | Run the suite | Terminal / CI command | `pytest tests/ai_assistant/test_golden_anchor_eval.py` | [Run the tests](#4-run-the-tests) |

### Optional / conditional / advanced

| # | What the user does | File / location | When needed | Details |
|---:|---|---|---|---|
| 8 | Copy AQuA config template | Project root `aqua_config.py` | To customize paths, thresholds, judge, or hooks in one place | [Optional configuration](#optional-configuration) |
| 9 | Add `hallucination_extractor` | `aqua_config.py` | When the project wants to define hallucination for its own domain | [Hallucination check](#hallucination-check-project-defined) |
| 10 | Instrument tool calls | Assistant/tool-calling code | When cases use `required_tools` or `forbidden_tools` | [Tracing & execution evidence](#tracing--execution-evidence), [What to capture](#what-to-capture) |
| 11 | Capture retrieved context | RAG/retrieval code or trace collector | When cases use `required_documents` or judge grounding | [What to capture](#what-to-capture), [Example trace](#example-trace) |
| 12 | Tune thresholds | `aqua_config.py` or per-case `threshold` | When reports show false failures or false passes | [Thresholds](#thresholds) |
| 13 | Enable the LLM judge | `aqua_config.py` or `AQUA_JUDGE_*` env vars | When semantic comparison cannot decide valid domain-specific answers | [LLM judge](#llm-judge) |
| 14 | Add structured-output validation | User project code / `tests/conftest.py` | When the assistant must return validated JSON | [Evaluation checks](#evaluation-checks), `response_model` note |
| 15 | Customize paths | `aqua_config.py`, env vars, or `--aqua-cases` | When not using default cases/data/report paths | [Optional configuration](#optional-configuration), [Run the tests](#4-run-the-tests) |
| 16 | Use local folder install | Vendor folder inside the user project | When the user wants a copied/vendored install instead of GitHub install | [Quick-and-dirty local folder install](#quick-and-dirty-local-folder-install) |
| 17 | Add CI/CD quality gate | `.github/workflows/*.yml` or other CI config | To run AQuA automatically in pipelines | [CI/CD integration](#cicd-integration) |
| 18 | Test multiple agents | `tests/conftest.py` | When the same golden-anchor suite should run against several agents | [Using AQuA with multiple AI agents](#using-aqua-with-multiple-ai-agents) |

## Evaluation checks

Checks are activated by the relevant case data or configuration. You don't need to enable every check for every scenario.

| Check | Enabled by | What it evaluates |
|---|---|---|
| `structural_compliance` | Evaluator `response_model` | Whether the response is valid JSON and conforms to the configured Pydantic model/schema |
| `execution_path` | `required_documents` | Whether expected documents appear in retrieved context/trace data |
| `content_rules` | `required_keywords` / `forbidden_keywords` | Required text is present and prohibited text is absent |
| `agent_logic` | `required_tools` / `forbidden_tools` | Expected tools were called (with expected parameters) and forbidden tools were not called |
| `expected_outcome` | Non-empty `expected_outcome` | Exact/normalized comparison, JSON-structure comparison, then semantic similarity |
| `llm_judge` | Judge configured and semantic layer needs escalation | Optional groundedness/completeness evaluation against the golden answer and retrieved context |
| `hallucination_check` | Project extractor configured and trace has `tool_outputs` | Project-defined contradictions between the assistant's answer and tool-fetched data |

> **Advanced:** `response_model` is not a golden-anchor case field. Set a Pydantic v2 `BaseModel` as `AQuAEvaluators.response_model` in your project when you want structured-output validation. Pydantic is optional and is not installed by AQuA; without it this check is `SKIPPED`, which counts as `MISSING_COVERAGE`. Most cases do not need this check.

## Install

Install the standalone framework directly from GitHub in your existing Python project:


```bash
pip install git+https://github.com/sshamay/aqua.git
```

AQuA registers as a pytest plugin on installation. **Pytest must already be installed in your project** (it is a peer dependency).

To upgrade:

```bash
pip install --upgrade git+https://github.com/sshamay/aqua.git
```

Requires Python 3.9 or newer.

### Quick-and-dirty local folder install

If you prefer not to install directly from GitHub, copy the whole standalone
repository folder into your project and install that folder:

```bash
mkdir -p vendor
cp -R /path/to/aqua vendor/aqua

# Normal install
pip install ./vendor/aqua

# Or editable, if you plan to modify the vendored copy
pip install -e ./vendor/aqua
```

Copy the whole folder so `pyproject.toml`, the pytest plugin entry point, the
`aqua` CLI, and package data remain available. Copying only `src/aqua` is not
enough for full behavior.

### Run the minimal example

The repository includes a tiny offline sample at
[`examples/minimal`](examples/minimal/README.md). It uses a deterministic
stand-in assistant and one golden-anchor case, with no network or API keys:

```bash
cd examples/minimal
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
pytest
```

Run artifacts are written to `examples/minimal/reports/`.

## Use it in your project

### 1. Add a golden-anchor dataset

AQuA ships two golden-anchor artifacts with different jobs:

- `src/aqua/sample_golden_anchor.json` — a broader **reference catalog** with six cases showing the case fields and how the major gates can be exercised. It is not runnable by itself; copy and adapt it.
- [`examples/minimal/tests/data/golden_anchor.json`](examples/minimal/tests/data/golden_anchor.json) — a one-case **runnable example** paired with a stub assistant and config. Use it to see an end-to-end pass.

Locate the installed reference catalog:

```bash
python -c "import aqua, pathlib; print(pathlib.Path(aqua.__file__).parent / 'sample_golden_anchor.json')"
```

Copy and customize it into the default location:

```text
tests/data/golden_anchor.json
```

Alternatively, point pytest to another cases file using `--aqua-cases` (see [Run the tests](#4-run-the-tests)).

### 2. Expose your AI agent through a pytest fixture

In your project's `tests/conftest.py`, provide the required `ai_assistant` fixture. AQuA is intentionally not tied to a particular AI library or agent implementation; your AI agent needs to satisfy the small contract below.

```python
import pytest

@pytest.fixture
def ai_assistant():
    return MyAssistant()
```

Your AI agent must provide:

- `ai_assistant.process_user_query(user_input)` — executes the scenario and returns the assistant result.
- `ai_assistant.trace_collector.get_trace_logs()` — returns a trace dict with `executed_tools`, `executed_tool_calls` (`[{name, parameters}]`), `tool_outputs`, and `retrieved_context`.

`retrieved_context` is a list of document IDs or context strings. `required_documents` are matched by exact membership in that list; there is no substring or fuzzy matching. If you declare `required_documents` but leave `retrieved_context` empty, the `execution_path` check fails.

Only the `ai_assistant` fixture is mandatory; optional pytest fixtures/configuration can be overridden in your project as needed.

### Tracing & execution evidence

AQuA can validate not only the final answer, but also parts of the AI agent's execution—such as tool usage, tool parameters, retrieved documents, and data returned by tools. **AQuA cannot inspect internal execution that your application does not expose.**

You do not need to replace an existing observability or tracing system. Capture the evidence relevant to the scenarios you want to test, then expose it through the trace collector contract AQuA consumes.

#### What to capture

| Trace field | What your application exposes | Used by AQuA |
|---|---|---|
| `executed_tools` | Tool names called during the run | Tool-use checks |
| `executed_tool_calls` | Tool names and invocation parameters (`[{name, parameters}]`) | Verifies expected tool calls and parameters |
| `retrieved_context` | List of retrieved document IDs or context strings | `required_documents` / execution-path checks, LLM-judge grounding |
| `tool_outputs` | Data returned by tools | Project-defined hallucination checks |

Capture only what your agent actually did. Do not populate trace fields with expected values from the test case; the trace must be observed evidence, not a copy of the assertions.

#### Example trace

The following is illustrative trace data, not a required internal implementation format for your agent:

```python
trace_logs = {
    "executed_tools": ["SearchPolicyDB"],
    "executed_tool_calls": [
        {
            "name": "SearchPolicyDB",
            "parameters": {"region": "UK", "topic": "paternity"}
        }
    ],
    "retrieved_context": ["uk_handbook_v2_p45"],
    "tool_outputs": {
        "SearchPolicyDB": {"weeks": 2, "pay_rate": "184.03 GBP"}
    }
}
```

`retrieved_context` must be a list. A non-list value fails the `execution_path`
check when `required_documents` are declared; for judge-only cases, a scalar is
accepted as a one-item context list.

#### Where to implement this

- **Inside your AI agent/application:** instrument tool invocations, retrieval, and tool responses wherever they occur.
- **In your host project's adapter/trace collector:** map the captured events/data to the fields AQuA reads. If you already have trace data, this can be a small adapter rather than a new tracing system.
- **In golden-anchor cases:** specify what AQuA should verify using `required_tools`, `required_documents`, keywords, and/or `expected_outcome`.

AQuA consumes the trace via `ai_assistant.trace_collector.get_trace_logs()`. The fixture name `ai_assistant` is part of the current pytest integration contract; in prose, this README refers to the system under test as an **AI agent**.

> **Coverage note:** If a trace-dependent check is configured but the required evidence is not available, the check cannot establish correctness. Treat skipped checks or `MISSING_COVERAGE` as a signal to improve instrumentation or test setup—not as a pass.

### 3. Add the pytest test entry

Create a thin test file, for example `tests/ai_assistant/test_golden_anchor_eval.py`:


```python
import pytest
from aqua.golden_anchor import assert_golden_anchor, run_golden_anchor_case

pytestmark = pytest.mark.ai_assistant

def test_golden_anchor_case(ai_assistant, aqua_evaluators_class, run_ledger, case_and_id):
    eval_result, ai_output = run_golden_anchor_case(
        ai_assistant, aqua_evaluators_class, run_ledger, case_and_id
    )
    assert_golden_anchor(eval_result, ai_output)
```

The plugin parametrizes this test over the golden-anchor cases. `run_golden_anchor_case` runs and evaluates the scenario and records it; `assert_golden_anchor` turns the result into a pytest assertion.

### 4. Run the tests

Run all golden-anchor scenarios:


```bash
pytest tests/ai_assistant/test_golden_anchor_eval.py
```

Use a different cases file:


```bash
pytest --aqua-cases path/to/cases.json
```

Run a specific scenario by its case ID:


```bash
pytest -k "GA-001"
```

## Golden-anchor case format

Each case describes a scenario and specifies only the checks you want to run. Example:


```json
{
  "case_id": "WEATHER-001",
  "scenario": "Weather response uses the weather tool and mentions the requested location",
  "user_input": "What is the weather near Denver?",
  "required_keywords": ["weather", "near Denver"],
  "forbidden_keywords": ["earthquake"],
  "required_tools": [
    {"name": "weather", "parameters": {"city": "Denver"}}
  ],
  "forbidden_tools": ["earthquakes"],
  "expected_outcome": "Weather observations near Denver.",
  "threshold": 0.9
}
```

### Case fields

| Field | Purpose |
|---|---|
| `case_id` | Unique scenario ID used in pytest IDs and reports |
| `scenario` | Short human-readable description of the test intent |
| `user_input` | Prompt/input sent to the assistant |
| `required_keywords` | Phrases expected in the response |
| `forbidden_keywords` | Phrases that must not appear in the response |
| `required_tools` | Expected tool calls; optionally specify parameters |
| `forbidden_tools` | Tools that must not be called |
| `required_documents` | Document IDs/context strings that must appear exactly in `retrieved_context` |
| `expected_outcome` | Reference answer for exact/JSON/semantic comparison; should be non-empty to enable this check |
| `threshold` | Optional case-specific aggregate threshold (0–1), overrides the default case threshold |
| `simulated_output` | Optional evaluator-focused override used to exercise evaluation behavior, not to simulate the assistant's real response |


**Tool parameter matching:** specify parameters to assert their values; use `"__ANY__"` when a parameter must be present but its value is dynamic.


## Optional configuration

AQuA runs with defaults. If you want to customize paths, thresholds, judge settings, or hallucination checks, copy the annotated config template into your project root:

```bash
python -c "import aqua, pathlib; print(pathlib.Path(aqua.__file__).parent / 'aqua_config.example.py')"
cp <printed-template-path> aqua_config.py
```

The plugin loads `aqua_config.py` from the pytest root, or from the path specified by `AQUA_CONFIG`. You can also override supported pytest fixtures in your `conftest.py`.

| Config key | Purpose | Default/fallback |
|---|---|---|
| `CASES_PATH` | Golden-anchor JSON file | `--aqua-cases` → `AQUA_CASES` → `tests/data/golden_anchor.json` |
| `DATA_DIR` | Directory for data used by `load_cases()` | `AQUA_DATA_DIR` → `tests/data` |
| `REPORT_DIR` | Report/dashboard output directory | `AQUA_REPORT_DIR` → `reports` |
| `THRESHOLDS` | Semantic, judge, and aggregate case thresholds | Framework defaults |
| `JUDGE` | Optional LLM judge provider/model configuration | `AQUA_JUDGE_*`; disabled by default |
| `hallucination_extractor` | Project-defined answer-vs-data mismatch function | Disabled by default |


### LLM judge

The LLM judge is **disabled by default**. This keeps a basic run offline, deterministic, and free from judge-model costs. It is an optional fallback when semantic comparison is insufficient—for example, when valid responses use different phrasing or need a groundedness/completeness judgment.

Use it when valid answers are phrased differently enough to fail semantic
similarity, or when correctness depends on groundedness/completeness against
retrieved context. Do not enable it to rescue failed keyword, tool-use, or
hallucination checks.

It supports OpenAI-compatible chat-completion endpoints with these provider names: `openai_compatible`, `openai`, `aihorde`, and `ollama`. Provider defaults for `base_url` and `api_key` are defined in `src/aqua/judge.py` (`_JUDGE_PROVIDER_DEFAULTS`); an unknown provider name raises `ValueError`. Configure it through `aqua_config.py` or `AQUA_JUDGE_*` environment variables.


### Thresholds

Default thresholds:


| Threshold | Default | Meaning |
|---|---:|---|
| `expected_outcome_semantic` | `0.6` | Minimum semantic similarity score for the lightweight semantic layer |
| `llm_judge_pass` | `0.3` | Minimum judge score required for the judge check to pass |
| `default_case` | `0.9` | Aggregate case score required when a case has no explicit `threshold` |


Tune thresholds only after comparing report outcomes with human judgment. A case-level `threshold` overrides `default_case` for that case.

When to tune:

- Good answers are failing with `ESCALATE_TO_HITL` → lower that case's `threshold`, or lower `default_case` globally.
- Bad answers are passing with `RELEASE` → raise that case's `threshold`, or raise `default_case` globally.
- A failure says `Semantic similarity 0.52 below threshold 0.6`, but the answer is acceptable → lower `expected_outcome_semantic`, or enable the LLM judge.
- Unrelated answers pass the semantic comparison → raise `expected_outcome_semantic`.
- Judge verdicts are too strict or too lenient → tune `llm_judge_pass`. This matters only when the judge is enabled.


### Hallucination check (project-defined)

AQuA does not impose one universal definition of hallucination. Your project can implement a checker that compares the assistant's response with the data returned by its tools:

```python
def hallucination_extractor(ai_output, tool_outputs) -> list[str]:
    # Return [] when no contradictions are found.
    # Return descriptions of detected mismatches otherwise.
    ...
```

- Return `[]`: the check passes.
- Return a non-empty list of mismatch descriptions: the check fails and those messages appear in the report.
- Omit the extractor, or set `hallucination_extractor = None`, to disable the check. If configured, return `[]` when the reply is consistent; returning `None` is treated as no mismatches.

This check runs only when an extractor is configured and trace `tool_outputs` are available.

## Results and quality gates

AQuA uses the numeric scores from active checks to calculate a case-level average. It compares that average with the configured threshold and produces an outcome such as `RELEASE` or `ESCALATE_TO_HITL`. A passing gate should be interpreted in the context of the checks that actually ran and the evidence available.

- **Passed checks** contribute a score of `1.0`.
- **Failed checks** contribute `0.0`.
- **Skipped checks** have no numeric score and may indicate incomplete coverage.
- **Missing coverage** is not equivalent to a successful evaluation.

Review the individual check results and failure details—not only the aggregate score—when deciding whether to release.

## Reports

After a pytest session, AQuA produces run-level artifacts in `reports/` (or your configured report directory), including:

- A timestamped run report: `aqua_run_<timestamp>.json`
- `latest.json` — most recent run
- `history.jsonl` — appended run history
- `dashboard.html` — HTML dashboard

The CLI can display KPIs or rebuild the dashboard from a saved run without rerunning the assistant:

```bash
aqua report
aqua report --run path/to/run.json
aqua dashboard
```

## CI/CD integration

AQuA can be run as part of your existing pytest workflow. In CI, install the project dependencies and AQuA, then run the golden-anchor test file. A pytest failure can be used as the pipeline's quality-gate signal.

Example GitHub Actions workflow (adapt Python version, dependency installation, and test path to your project):

```yaml
name: AI quality evaluation

on: [push, pull_request]

jobs:
  golden-anchor-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pip install git+https://github.com/sshamay/aqua.git
      - run: pytest tests/ai_assistant/test_golden_anchor_eval.py
```

If your agent requires secrets, external services, or an LLM judge, configure those in your CI environment and avoid committing credentials. For a low-cost, predictable pipeline, keep the judge disabled until you need it.

## Using AQuA with multiple AI agents

You can run the same golden-anchor suite against different AI agents by parametrizing your project's `ai_assistant` fixture. This avoids duplicating the scenarios while generating separate results for each implementation.

```python
import pytest
from my_project.agents import WeatherAgent, FinanceAgent

@pytest.fixture(params=["weather", "finance"])
def ai_assistant(request):
    if request.param == "weather":
        return WeatherAgent()
    if request.param == "finance":
        return FinanceAgent()
    raise ValueError(f"Unsupported agent: {request.param}")
```

## What this project is—and isn't

**This project provides:** a reusable golden-anchor evaluation runner and pytest integration, configurable quality checks, optional semantic/LLM-assisted evaluation, run-level KPI/reporting, and a dashboard.

**This project does not claim to be the full AQuA framework.** The broader AQuA approach covers the architecture and quality-engineering practices for AI applications; this repository implements a specific testing capability within that larger approach. It also does not replace your application's own integration, security, performance, observability, or domain-specific testing.

## Limitations and known issues

AQuA is a golden-anchor evaluation layer, not a full AI quality platform. The host project owns the assistant, trace fidelity, golden dataset, domain-specific hallucination definition, and HITL workflow. Evaluation is limited by the evidence your adapter records; missing checks are excluded from confidence rather than silently treated as passes.

See [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for the full list of scope boundaries, contract limits, reporting constraints, expected adversarial failures, and historical validation notes.

## Further reading

- **Standalone project:** [GitHub repository](https://github.com/sshamay/aqua)
- **Broader AQuA framework:** [The AQuA Framework: Architecting Quality for AI Applications](https://medium.com/@shay.shamay/the-aqua-framework-architecting-quality-for-ai-applications-de61b533e406)
