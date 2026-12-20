"""Command-line entry point for ops-update-concision-linter."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .linter import lint_update, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ops-update-lint",
        description="Lint an operational status update for concise, actionable structure.",
    )
    parser.add_argument("input", type=Path, help="Markdown status update to lint.")
    parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="Report format. Defaults to json.",
    )
    parser.add_argument("--output", type=Path, help="Optional report output path.")
    parser.add_argument(
        "--max-bullet-words",
        type=int,
        default=24,
        help="Maximum words allowed per bullet. Defaults to 24.",
    )
    parser.add_argument(
        "--max-summary-words",
        type=int,
        default=55,
        help="Maximum words allowed in the summary. Defaults to 55.",
    )
    parser.add_argument(
        "--max-total-words",
        type=int,
        default=180,
        help="Maximum words allowed in the whole update. Defaults to 180.",
    )
    parser.add_argument(
        "--no-fail",
        action="store_true",
        help="Always exit 0 after writing the report.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.max_bullet_words < 1 or args.max_summary_words < 1 or args.max_total_words < 1:
        parser.error("word limit options must be positive integers")

    try:
        text = args.input.read_text(encoding="utf-8")
    except OSError as exc:
        report = {
            "valid": False,
            "score": 0,
            "word_count": 0,
            "section_count": 0,
            "issue_count": 1,
            "issues": [
                {
                    "code": "input_read_error",
                    "severity": "error",
                    "message": str(exc),
                    "location": str(args.input),
                    "suggestion": "Provide a readable Markdown input file.",
                }
            ],
            "sections": {},
        }
        payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
        _write_or_print(payload, args.output)
        return 0 if args.no_fail else 2

    report = lint_update(
        text,
        max_bullet_words=args.max_bullet_words,
        max_summary_words=args.max_summary_words,
        max_total_words=args.max_total_words,
    )
    if args.format == "markdown":
        payload = render_markdown(report)
    else:
        payload = json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n"

    _write_or_print(payload, args.output)
    return 0 if args.no_fail or report.valid else 1


def _write_or_print(payload: str, output: Path | None) -> None:
    if output is None:
        sys.stdout.write(payload)
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(payload, encoding="utf-8")
    print(f"Wrote report to {output}")


if __name__ == "__main__":
    raise SystemExit(main())
