import json

import pytest

from aqua.dashboard import render


def _write_report_dir(path):
    latest = {
        "generated_at": "2026-01-01T00:00:00Z",
        "git_commit": "abc123",
        "duration_seconds": 1.5,
        "kpis": {
            "pass_rate": 1.0,
            "aggregate_confidence": {"mean": 1.0},
        },
    }
    run = {
        "generated_at": "2026-01-01T00:00:00Z",
        "kpis": {
            "pass_rate": 1.0,
            "aggregate_confidence": {"mean": 1.0},
            "sent_to_hitl": {"count": 0},
            "sent_to_judge": {"count": 0},
            "per_check": {"content_rules": {"pass_rate": 1.0}},
        },
    }
    (path / "latest.json").write_text(json.dumps(latest), encoding="utf-8")
    (path / "history.jsonl").write_text(json.dumps(run) + "\n", encoding="utf-8")


@pytest.mark.unit
def test_render_handles_zero_hitl_and_judge_counts(tmp_path):
    _write_report_dir(tmp_path)
    out_path = tmp_path / "dashboard.html"

    result = render(str(tmp_path), str(out_path))

    assert result == str(out_path)
    assert out_path.exists()
    assert "<svg" in out_path.read_text(encoding="utf-8")
