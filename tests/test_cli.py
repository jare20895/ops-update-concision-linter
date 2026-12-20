import json
from pathlib import Path

from ops_update_concision_linter.cli import main


FIXTURES = Path(__file__).resolve().parents[1] / "examples"


def test_cli_good_fixture_outputs_expected_json(capsys) -> None:
    status = main([str(FIXTURES / "good-update.md")])

    assert status == 0
    report = json.loads(capsys.readouterr().out)
    expected = json.loads((FIXTURES / "expected-good-report.json").read_text(encoding="utf-8"))
    assert report == expected


def test_cli_noisy_fixture_fails_and_can_write_markdown(tmp_path, capsys) -> None:
    output = tmp_path / "report.md"

    status = main([str(FIXTURES / "noisy-update.md"), "--format", "markdown", "--output", str(output)])

    assert status == 1
    assert "Wrote report to" in capsys.readouterr().out
    markdown = output.read_text(encoding="utf-8")
    assert "# Ops Update Lint Report: FAIL" in markdown
    assert "next_step_missing_owner_or_due" in markdown


def test_cli_no_fail_keeps_exit_zero_for_invalid_update(capsys) -> None:
    status = main([str(FIXTURES / "invalid-update.md"), "--no-fail"])

    assert status == 0
    report = json.loads(capsys.readouterr().out)
    assert report["valid"] is False
    assert {issue["code"] for issue in report["issues"]} == {
        "missing_section",
        "summary_not_single_point",
    }
