"""Deterministic rules for concise operational status updates."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

REQUIRED_SECTIONS = ("summary", "blockers", "decisions needed", "next steps")
SECTION_ALIASES = {
    "decision needed": "decisions needed",
    "decisions": "decisions needed",
    "next step": "next steps",
}
HEDGE_TERMS = (
    "maybe",
    "might",
    "possibly",
    "probably",
    "hopefully",
    "kind of",
    "sort of",
)
DEFAULT_MAX_BULLET_WORDS = 24
DEFAULT_MAX_SUMMARY_WORDS = 55
DEFAULT_MAX_TOTAL_WORDS = 180


@dataclass(frozen=True)
class LintIssue:
    """One lint finding."""

    code: str
    severity: str
    message: str
    location: str
    suggestion: str

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "location": self.location,
            "suggestion": self.suggestion,
        }


@dataclass(frozen=True)
class LintReport:
    """Machine-readable lint result."""

    valid: bool
    score: int
    word_count: int
    section_count: int
    issue_count: int
    issues: tuple[LintIssue, ...]
    sections: dict[str, list[str]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "score": self.score,
            "word_count": self.word_count,
            "section_count": self.section_count,
            "issue_count": self.issue_count,
            "issues": [issue.to_dict() for issue in self.issues],
            "sections": self.sections,
        }


def lint_update(
    text: str,
    *,
    max_bullet_words: int = DEFAULT_MAX_BULLET_WORDS,
    max_summary_words: int = DEFAULT_MAX_SUMMARY_WORDS,
    max_total_words: int = DEFAULT_MAX_TOTAL_WORDS,
) -> LintReport:
    """Lint a Markdown-like operational status update."""

    if not text.strip():
        issue = LintIssue(
            code="empty_update",
            severity="error",
            message="Status update is empty.",
            location="document",
            suggestion="Provide summary, blockers, decisions needed, and next steps sections.",
        )
        return _build_report(text, {}, [issue])

    sections = _parse_sections(text)
    issues: list[LintIssue] = []

    for name in REQUIRED_SECTIONS:
        if name not in sections:
            issues.append(
                LintIssue(
                    code="missing_section",
                    severity="error",
                    message=f"Missing required section: {name}.",
                    location="document",
                    suggestion=f"Add a '{name.title()}' section.",
                )
            )

    word_count = _word_count(text)
    if word_count > max_total_words:
        issues.append(
            LintIssue(
                code="too_long",
                severity="warning",
                message=f"Update has {word_count} words, above the {max_total_words}-word target.",
                location="document",
                suggestion="Move detail to links or appendices and keep the operational update scannable.",
            )
        )

    summary_items = sections.get("summary", [])
    if len(summary_items) != 1:
        issues.append(
            LintIssue(
                code="summary_not_single_point",
                severity="error",
                message="Summary should contain exactly one concise point.",
                location="summary",
                suggestion="Use one sentence or one bullet that states the current state.",
            )
        )
    elif _word_count(summary_items[0]) > max_summary_words:
        issues.append(
            LintIssue(
                code="summary_too_long",
                severity="warning",
                message=f"Summary has {_word_count(summary_items[0])} words.",
                location="summary",
                suggestion=f"Keep the summary at or below {max_summary_words} words.",
            )
        )

    for section_name, lines in sections.items():
        if section_name in REQUIRED_SECTIONS and not lines:
            issues.append(
                LintIssue(
                    code="empty_section",
                    severity="error",
                    message=f"{section_name.title()} section is empty.",
                    location=section_name,
                    suggestion="Add at least one explicit bullet or write 'None'.",
                )
            )
        for index, line in enumerate(lines, start=1):
            words = _word_count(line)
            if words > max_bullet_words:
                issues.append(
                    LintIssue(
                        code="bullet_too_long",
                        severity="warning",
                        message=f"Bullet {index} in {section_name} has {words} words.",
                        location=f"{section_name} bullet {index}",
                        suggestion=f"Keep each bullet at or below {max_bullet_words} words.",
                    )
                )
            if _has_hedging(line):
                issues.append(
                    LintIssue(
                        code="hedging_language",
                        severity="warning",
                        message=f"Bullet {index} in {section_name} uses vague hedge language.",
                        location=f"{section_name} bullet {index}",
                        suggestion="Replace uncertain phrasing with an owner, date, risk, or explicit unknown.",
                    )
                )

    _check_blockers(sections, issues)
    _check_decisions(sections, issues)
    _check_next_steps(sections, issues)

    return _build_report(text, sections, issues)


def render_markdown(report: LintReport) -> str:
    """Render a human-readable report."""

    status = "PASS" if report.valid else "FAIL"
    lines = [
        f"# Ops Update Lint Report: {status}",
        "",
        f"- Score: {report.score}/100",
        f"- Words: {report.word_count}",
        f"- Sections found: {report.section_count}",
        f"- Issues: {report.issue_count}",
    ]
    if report.issues:
        lines.extend(["", "## Issues"])
        for issue in report.issues:
            lines.append(f"- **{issue.severity.upper()} {issue.code}** ({issue.location}): {issue.message}")
            lines.append(f"  - Suggestion: {issue.suggestion}")
    else:
        lines.extend(["", "No lint issues found."])
    return "\n".join(lines) + "\n"


def _parse_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        heading = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if heading:
            current = _normalize_heading(heading.group(1))
            sections.setdefault(current, [])
            continue
        if current is None or not line:
            continue
        content = re.sub(r"^[-*]\s+", "", line).strip()
        if content:
            sections[current].append(content)
    return sections


def _normalize_heading(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9 ]+", "", value.lower()).strip()
    return SECTION_ALIASES.get(normalized, normalized)


def _word_count(value: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", value))


def _has_hedging(value: str) -> bool:
    lowered = value.lower()
    return any(re.search(rf"\b{re.escape(term)}\b", lowered) for term in HEDGE_TERMS)


def _check_blockers(sections: dict[str, list[str]], issues: list[LintIssue]) -> None:
    blockers = sections.get("blockers", [])
    if _is_none_only(blockers):
        return
    for index, blocker in enumerate(blockers, start=1):
        lowered = blocker.lower()
        if "owner:" not in lowered or "needed:" not in lowered:
            issues.append(
                LintIssue(
                    code="blocker_missing_owner_or_need",
                    severity="error",
                    message="Blocker does not include both owner and needed action.",
                    location=f"blockers bullet {index}",
                    suggestion="Use 'Owner: <name>; Needed: <specific action>'.",
                )
            )


def _check_decisions(sections: dict[str, list[str]], issues: list[LintIssue]) -> None:
    decisions = sections.get("decisions needed", [])
    if _is_none_only(decisions):
        return
    for index, decision in enumerate(decisions, start=1):
        lowered = decision.lower()
        if "by:" not in lowered or "options:" not in lowered:
            issues.append(
                LintIssue(
                    code="decision_missing_due_or_options",
                    severity="error",
                    message="Decision request does not include both due timing and options.",
                    location=f"decisions needed bullet {index}",
                    suggestion="Use 'By: <date/time>; Options: <A>/<B>; Recommend: <choice>'.",
                )
            )


def _check_next_steps(sections: dict[str, list[str]], issues: list[LintIssue]) -> None:
    steps = sections.get("next steps", [])
    if _is_none_only(steps):
        issues.append(
            LintIssue(
                code="next_steps_none",
                severity="warning",
                message="Next steps is marked as none.",
                location="next steps",
                suggestion="Use at least one owner-bound action unless the work is truly complete.",
            )
        )
        return
    for index, step in enumerate(steps, start=1):
        lowered = step.lower()
        if "owner:" not in lowered or "due:" not in lowered:
            issues.append(
                LintIssue(
                    code="next_step_missing_owner_or_due",
                    severity="error",
                    message="Next step does not include both owner and due timing.",
                    location=f"next steps bullet {index}",
                    suggestion="Use 'Owner: <name>; Due: <date/time>; Action: <verb phrase>'.",
                )
            )


def _is_none_only(lines: list[str]) -> bool:
    return len(lines) == 1 and lines[0].strip().lower() in {"none", "n/a", "na"}


def _build_report(text: str, sections: dict[str, list[str]], issues: list[LintIssue]) -> LintReport:
    error_count = sum(1 for issue in issues if issue.severity == "error")
    warning_count = sum(1 for issue in issues if issue.severity == "warning")
    score = max(0, 100 - error_count * 25 - warning_count * 10)
    return LintReport(
        valid=error_count == 0,
        score=score,
        word_count=_word_count(text),
        section_count=len(sections),
        issue_count=len(issues),
        issues=tuple(issues),
        sections=sections,
    )
