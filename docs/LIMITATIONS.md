# Limitations and known issues

AQuA is a **golden-anchor evaluation layer**, not a complete AI quality platform. This document records deliberate scope boundaries, operational constraints, and issues observed during validation. Nothing here implies a runtime dependency on any particular host application.

## 1. Scope boundaries

| Boundary | What AQuA provides | What remains the host project's job |
|---|---|---|
| System under test | A pytest fixture contract (`ai_assistant`) and a runner | Implement the real assistant, tools, retrieval, and prompts |
| Evidence | A trace contract consumed by the evaluator | Instrument the assistant and report truthful `tool_outputs` |
| Golden dataset | Case JSON schema and one pytest case per entry | Curate, version, and review the cases |
| Hallucination | A gate plus a host-defined extractor hook | Decide which claims count as contradictions |
| Confidence | Aggregate scores and HITL routing outcome | Build the actual human review workflow |
| Quality coverage | Deterministic, semantic, and optional LLM checks | Security, performance, load, and end-user acceptance testing |

AQuA does not replace application integration tests, security testing, performance testing, or production observability.

## 2. Evaluation contract limits

| Limit | Consequence | Mitigation |
|---|---|---|
| `retrieved_context` must be a list | A non-list value fails `execution_path` by design | Normalize context to `list[str]` in your adapter |
| `required_documents` uses exact membership | Paraphrased or reordered document IDs will not match | Use stable document identifiers |
| `required_tools` uses exact names and parameter values | Fuzzy or approximate tool matching is not supported | Keep tool contracts explicit in the golden case |
| `tool_outputs` must be a dict keyed by endpoint | The hallucination gate cannot compare claims without fetched data | Record raw tool results in the trace collector |
| Keyword checks are substring-based | They do not understand semantics, negation, or grammar | Prefer distinctive keywords; use semantic/judge layers for meaning |
| `aqua_config.py` wins over `AQUA_*` variables | A stale host config can silently override CI env vars | Keep config committed and reviewed |
| CI coverage is Ubuntu-only | macOS and Windows behavior is not continuously verified | Run the suite locally on the platforms you deploy |

## 3. Evaluation accuracy limits

- **No universal hallucination definition.** A hallucination is whatever the host project's `hallucination_extractor` reports as a contradiction between a reply claim and `tool_outputs`. The gate is generic; the claim extraction is not.
- **Regex extractors are narrow.** They can handle a defined reply format, but they do not understand arbitrary language. The minimal example recognizes order-status claims and negation; it is a teaching example, not a production fact-checker.
- **The semantic layer is cheap, not authoritative.** `expected_outcome` may let unrelated answers pass when wording overlaps. Enable the LLM judge for cases where deterministic and semantic checks cannot decide.
- **The judge is probabilistic and off by default.** Enabling it requires a model/provider and may introduce network access or data-egress considerations. Judge verdicts should be monitored, not trusted blindly.
- **Missing checks are excluded from confidence.** A case with no tool requirements, no fetched data, or no judge does not get those checks counted. Interpret pass rates together with the active-check list in the report.
- **HITL is a routing decision.** AQuA can mark a case `ESCALATE_TO_HITL`; it does not create tickets, assign reviewers, or track resolution.

## 4. Reporting limits

- The dashboard is a **static, self-contained HTML file** generated from `reports/latest.json` and `reports/history.jsonl`. It has no server, authentication, or multi-user workflow.
- Trend charts need repeated runs. A first run produces a single point, not a trend.
- Deleting or rotating the report ledger removes historical context from the dashboard.
- Reports record what the evaluator observed. They do not prove that the trace collector captured every real tool call.

## 5. Known issues and validation notes

### 5.1 Expected adversarial failures

Pre-release validation used a baseline corpus with intentionally failing cases. The observed failures were expected negative tests, not framework defects:

| Case range | Intended gate failure |
|---|---|
| 011 | `content_rules`: required keyword missing |
| 012 | `content_rules`: forbidden keyword present |
| 013 | `agent_logic`: required tool not called |
| 014 | `agent_logic`: forbidden tool called |
| 015 | `expected_outcome`: semantic mismatch |
| 018 | `hallucination_check`: fabricated numeric claims |
| 019 | Complex multi-constraint task |
| 020 | HITL escalation trigger |

Do not treat those failures as regressions when reusing a similar corpus. They exist to prove that each gate can fail.

### 5.2 Hallucination gate validation

The hallucination gate was validated against a real host-project extractor before the code was extracted into this standalone repository. In one intentional adversarial case, the assistant claimed:

```text
Found 50 recent earthquakes (strongest magnitude 7.5) near Seattle.
```

The raw tool data contained five events with a maximum magnitude of 4.6. The extractor returned:

```text
summary says 50 earthquakes, raw JSON has 5;
summary says strongest magnitude 7.5, raw JSON max is 4.6
```

`hallucination_check` failed with exactly those contradictions while the other gates passed. This confirms that the gate uses host-provided evidence rather than a generic guess.

### 5.3 Sample artifacts

AQuA ships two distinct golden-anchor artifacts:

- `src/aqua/sample_golden_anchor.json` is a broader **reference catalog**. It demonstrates the case schema and the major gates, but it has no assistant or config and is not runnable by itself.
- `examples/minimal/tests/data/golden_anchor.json` is the **runnable one-case example**, paired with a stub assistant, config, and report generation.

Earlier copies of the packaged catalog and dashboard copy contained domain-specific wording from the validation host. Those strings were illustrative only and did not imply a dependency. In this release the catalog is project-agnostic, and the runnable example is the single end-to-end path.

## 6. Intentionally out of scope for v0.1.0

- Built-in domain-specific hallucination extractors
- Fuzzy tool/document matching
- Automatic golden-dataset generation from production traffic
- A hosted dashboard or approval workflow
- Windows/macOS CI jobs
- Async-native evaluation runners

Track these as future work rather than assuming they are present in the current release.
