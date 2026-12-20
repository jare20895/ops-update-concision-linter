from ops_update_concision_linter.linter import lint_update, render_markdown


GOOD_UPDATE = """# Summary
- Data migration remains on track; validation pass two finished and cutover rehearsal starts Tuesday.

# Blockers
- None

# Decisions Needed
- By: Tuesday 15:00; Options: extend freeze/continue plan; Recommend: continue plan.

# Next Steps
- Owner: Priya; Due: Tuesday 12:00; Action: publish rehearsal checklist.
- Owner: Marcus; Due: Tuesday 16:00; Action: confirm rollback contacts.
"""


NOISY_UPDATE = """# Summary
- The migration is kind of moving along and there are a number of details that the team is working through, but hopefully things will be fine if everyone keeps watching the channels and looking at the doc.

# Blockers
- Vendor access is still not fixed.

# Decisions Needed
- Need leadership to decide on the freeze.

# Next Steps
- Someone should probably follow up later.
"""


def test_good_update_passes_with_expected_sections() -> None:
    report = lint_update(GOOD_UPDATE)

    assert report.valid is True
    assert report.score == 100
    assert report.issue_count == 0
    assert set(report.sections) == {"summary", "blockers", "decisions needed", "next steps"}


def test_noisy_update_fails_with_actionable_codes() -> None:
    report = lint_update(NOISY_UPDATE)

    assert report.valid is False
    codes = {issue.code for issue in report.issues}
    assert "bullet_too_long" in codes
    assert "hedging_language" in codes
    assert "blocker_missing_owner_or_need" in codes
    assert "decision_missing_due_or_options" in codes
    assert "next_step_missing_owner_or_due" in codes


def test_empty_update_is_machine_readable_error() -> None:
    report = lint_update("   ")

    assert report.valid is False
    assert report.score == 75
    assert report.issues[0].code == "empty_update"


def test_markdown_report_contains_status_and_suggestions() -> None:
    markdown = render_markdown(lint_update(NOISY_UPDATE))

    assert "# Ops Update Lint Report: FAIL" in markdown
    assert "Suggestion:" in markdown
    assert "blocker_missing_owner_or_need" in markdown
