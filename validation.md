# Validation

Validated on 2026-05-24 with Python 3 and local files only. No dev server or network service was started.

## Automated Tests

Command:

```bash
PYTHONPATH=src python -m pytest -q
```

Output:

```text
.......                                                                  [100%]
7 passed in 0.11s
```

Why this is correct: tests cover passing updates, noisy updates, empty input, Markdown rendering, CLI JSON output, CLI Markdown output, file writing, and `--no-fail` exit behavior.

## Static Checks

Command:

```bash
PYTHONPATH=src python -m compileall -q src tests
```

Output: no output, exit code 0.

Command:

```bash
python -m ruff check .
```

Output:

```text
All checks passed!
```

## Happy Path Fixture

Command:

```bash
PYTHONPATH=src python -m ops_update_concision_linter.cli examples/good-update.md > /tmp/ops-good-report.json; status=$?; printf 'exit=%s\n' "$status"; diff -u examples/expected-good-report.json /tmp/ops-good-report.json
```

Input: `examples/good-update.md`.

Output:

```text
exit=0
```

The diff command produced no output, which confirms the generated JSON exactly matches `examples/expected-good-report.json`.

Why this is correct: the fixture includes all required sections, no blockers, a decision with `By:` and `Options:`, and next steps with `Owner:` and `Due:`.

## Noisy Update Fixture

Command:

```bash
PYTHONPATH=src python -m ops_update_concision_linter.cli examples/noisy-update.md --format markdown --output /tmp/ops-noisy-report.md; status=$?; printf 'exit=%s\n' "$status"; sed -n '1,80p' /tmp/ops-noisy-report.md
```

Input: `examples/noisy-update.md`.

Output excerpt:

```text
Wrote report to /tmp/ops-noisy-report.md
exit=1
# Ops Update Lint Report: FAIL

- Score: 0/100
- Words: 62
- Sections found: 4
- Issues: 6
```

The report included `bullet_too_long`, `hedging_language`, `blocker_missing_owner_or_need`, `decision_missing_due_or_options`, and `next_step_missing_owner_or_due`.

Why this is correct: the fixture intentionally uses vague language and omits owner, due, needed-action, and decision-option details.

## Invalid Structure Fixture

Command:

```bash
PYTHONPATH=src python -m ops_update_concision_linter.cli examples/invalid-update.md --no-fail; status=$?; printf 'exit=%s\n' "$status"
```

Input: `examples/invalid-update.md`.

Output excerpt:

```text
"valid": false
"score": 0
"section_count": 0
"word_count": 10
exit=0
```

The report listed missing required sections for summary, blockers, decisions needed, and next steps.

Why this is correct: `--no-fail` keeps the process exit code at 0 for agent workflow collection while preserving machine-readable validation failure in the report.

## Fixture Secret Scan

Command:

```bash
rg -n "secret|password|token|api[_-]?key|authorization|bearer" examples README.md src tests || true
```

Output: no matches after `README.md` was created.

Why this is correct: fixtures and docs do not contain real secrets or credential-like sample data.
