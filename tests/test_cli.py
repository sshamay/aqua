import json
import sys

import pytest

from aqua import cli


@pytest.mark.unit
def test_cli_report_accepts_run_option(tmp_path, monkeypatch, capsys):
    run_path = tmp_path / "run.json"
    run_path.write_text(json.dumps({"kpis": {}}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["aqua", "report", "--run", str(run_path)])

    cli.main()

    assert "AI Quality Evaluation Report" in capsys.readouterr().out


@pytest.mark.unit
def test_cli_dashboard_accepts_report_dir_and_out(tmp_path, monkeypatch, capsys):
    (tmp_path / "latest.json").write_text(
        json.dumps({
            "generated_at": "2026-01-01T00:00:00Z",
            "kpis": {"pass_rate": 1.0, "aggregate_confidence": {"mean": 1.0}},
        }),
        encoding="utf-8",
    )
    (tmp_path / "history.jsonl").write_text(
        json.dumps({
            "generated_at": "2026-01-01T00:00:00Z",
            "kpis": {
                "pass_rate": 1.0,
                "aggregate_confidence": {"mean": 1.0},
                "sent_to_hitl": {"count": 0},
                "sent_to_judge": {"count": 0},
            },
        }) + "\n",
        encoding="utf-8",
    )
    out_path = tmp_path / "dashboard.html"
    monkeypatch.setattr(
        sys,
        "argv",
        ["aqua", "dashboard", "--report-dir", str(tmp_path), "--out", str(out_path)],
    )

    cli.main()

    assert out_path.exists()
    assert "Dashboard written to" in capsys.readouterr().out
