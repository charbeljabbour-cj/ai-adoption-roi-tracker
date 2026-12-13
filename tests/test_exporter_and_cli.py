"""Tests for Markdown/HTML executive summary exports and CLI commands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai_adoption_roi.cli import main


def test_cli_summary_and_executive_report_export(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_sum = main(["summary"])
    assert exit_sum == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["total_use_cases"] == 4
    assert len(summary["at_risk_deployments"]) == 1

    out_dir = tmp_path / "exec_reports"
    exit_exp = main(["export-report", "--out-dir", str(out_dir)])
    assert exit_exp == 0
    _ = capsys.readouterr()

    md_file = out_dir / "executive_summary.md"
    html_file = out_dir / "executive_dashboard.html"
    assert md_file.is_file()
    assert html_file.is_file()

    md_text = md_file.read_text(encoding="utf-8")
    html_text = html_file.read_text(encoding="utf-8")
    assert "Enterprise AI Program Executive Summary" in md_text
    assert "UC-102" in md_text
    assert "Enterprise AI Adoption" in html_text
    assert "Supply Chain" in html_text
