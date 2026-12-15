"""Command line: ``manuscript-preflight paper.pdf``."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from . import __version__
from .checks import FAIL, WARN, Settings, as_dict, run_checks, worst
from .inspect_pdf import inspect

_MARK = {"ok": "  ok", "info": "info", "warn": "WARN", "fail": "FAIL"}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="manuscript-preflight",
        description="Check a paper's PDF for what submission systems and printers reject: unembedded and "
        "Type 3 fonts, tiny figure text, low-resolution images, half-empty pages, author metadata, page limits.",
    )
    p.add_argument("pdf", nargs="+", help="PDF file(s) to check")
    p.add_argument("--min-dpi", type=float, default=300, help="lowest acceptable image resolution (default 300)")
    p.add_argument(
        "--min-figure-font", type=float, default=5, help="smallest acceptable text in figures, in pt (default 5)"
    )
    p.add_argument(
        "--min-fill", type=float, default=0.8, help="pages (except the last) should be filled to this fraction (0.8)"
    )
    p.add_argument("--max-pages", type=int, help="fail when the PDF has more pages than this")
    p.add_argument("--max-main-pages", type=int, help="fail when the text before the References heading is longer")
    p.add_argument("--double-blind", action="store_true", help="fail when the document properties name an author")
    p.add_argument("--no-type3", action="store_true", help="fail (not just warn) on Type 3 fonts")
    p.add_argument("--strict", action="store_true", help="exit non-zero on warnings too")
    p.add_argument("--json", action="store_true", help="print the full result as JSON")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _utf8_output() -> None:
    # Write UTF-8 everywhere; a redirected stream on Windows would otherwise use the ANSI code page and fail
    # on non-ASCII file names and font names.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    _utf8_output()
    settings = Settings(
        min_dpi=args.min_dpi,
        min_figure_font=args.min_figure_font,
        min_fill=args.min_fill,
        max_pages=args.max_pages,
        max_main_pages=args.max_main_pages,
        double_blind=args.double_blind,
        allow_type3=not args.no_type3,
    )
    results = []
    exit_code = 0
    for path in args.pdf:
        try:
            report = inspect(path)
        except Exception as exc:  # unreadable or encrypted PDFs are reported, not raised
            print(f"{path}: cannot read PDF ({type(exc).__name__}: {exc})", file=sys.stderr)
            exit_code = 2
            continue
        checks = run_checks(report, settings)
        status = worst(checks)
        if status == FAIL or (args.strict and status == WARN):
            exit_code = max(exit_code, 1)
        if args.json:
            results.append(as_dict(report, checks))
            continue
        print(f"{path}  ({len(report.pages)} pages)")
        for check in checks:
            print(f"  {_MARK[check.status]}  {check.id:<12} {check.summary}")
            for item in check.items:
                print(f"              - {item}")
    if args.json and (results or len(args.pdf) > 1):
        # One input prints its object; several print a list (unreadable files are left out and set exit code 2).
        json.dump(results[0] if len(args.pdf) == 1 else results, sys.stdout, indent=2, ensure_ascii=False)
        print()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
