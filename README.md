# ops-update-concision-linter

Local CLI that lints operational status updates for concise, actionable structure. It checks for a crisp summary, explicit blockers, decision requests, and owner-bound next steps.

Safe public boundary: this is a deterministic linter only. It does not send reports, integrate with messaging systems, host a reporting platform, process credentials, or make workflow decisions.

## Input Format

Provide a Markdown file with these headings:

- `# Summary`
- `# Blockers`
- `# Decisions Needed`
- `# Next Steps`

Rules:

- Summary should be one concise point.
- Blockers may be `None`; otherwise each blocker should include `Owner:` and `Needed:`.
- Decisions may be `None`; otherwise each decision should include `By:` and `Options:`.
- Next steps should include `Owner:` and `Due:`.
- Bullets should stay short and avoid vague hedge terms such as `maybe`, `possibly`, or `hopefully`.

## Usage

Run from this project directory:

```bash
PYTHONPATH=src python -m ops_update_concision_linter.cli examples/good-update.md
```

Default output is JSON. Use Markdown output when humans will review the report:

```bash
PYTHONPATH=src python -m ops_update_concision_linter.cli examples/noisy-update.md --format markdown
```

Write a report to a file:

```bash
PYTHONPATH=src python -m ops_update_concision_linter.cli examples/noisy-update.md --format markdown --output /tmp/ops-noisy-report.md
```

Exit codes:

- `0`: update passed, or `--no-fail` was used
- `1`: lint findings include at least one error
- `2`: input file could not be read

## Example JSON

`examples/good-update.md` produces `examples/expected-good-report.json` with `valid: true`, `score: 100`, and no issues.

## Development

```bash
PYTHONPATH=src python -m pytest -q
PYTHONPATH=src python -m compileall -q src tests
python -m ruff check .
```

## Non-Goals

- No hosted service or dashboard.
- No Slack, email, Jira, or reporting-platform integration.
- No autonomous status rewrite or task routing.
- No credential handling or live customer-data processing.
