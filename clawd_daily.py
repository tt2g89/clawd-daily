#!/usr/bin/env python3
"""clawd-daily: manage daily memory logs under ./memory/YYYY-MM-DD.md

Design goals:
- Standard library only.
- Works from the current working directory (project/workspace root).
- Clear errors, predictable behavior.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
from pathlib import Path
from typing import Iterable

KEYWORDS = ("TODO", "FIXME")


def eprint(*args: object) -> None:
    print(*args, file=sys.stderr)


def today_date() -> _dt.date:
    # Use local time; Clawdbot runs UTC by default, but this keeps behavior intuitive.
    return _dt.datetime.now().date()


def now_hhmm() -> str:
    return _dt.datetime.now().strftime("%H:%M")


def memory_dir(root: Path) -> Path:
    return root / "memory"


def daily_path(root: Path, d: _dt.date) -> Path:
    return memory_dir(root) / f"{d.isoformat()}.md"


def ensure_memory_dir(root: Path) -> Path:
    md = memory_dir(root)
    try:
        md.mkdir(parents=True, exist_ok=True)
    except OSError as ex:
        raise SystemExit(f"ERROR: Could not create directory '{md}': {ex}")
    return md


def ensure_daily_file(path: Path, d: _dt.date, template: str | None = None) -> None:
    if path.exists():
        return
    header = f"# {d.isoformat()}\n\n"
    body = ""
    if template:
        body = template.rstrip() + "\n"
        if not body.endswith("\n\n"):
            body += "\n"

    try:
        path.write_text(header + body, encoding="utf-8")
    except OSError as ex:
        raise SystemExit(f"ERROR: Could not write '{path}': {ex}")


def read_template(template_path: str | None) -> str | None:
    if not template_path:
        return None
    p = Path(template_path)
    if not p.exists():
        raise SystemExit(f"ERROR: Template file not found: {p}")
    try:
        return p.read_text(encoding="utf-8")
    except OSError as ex:
        raise SystemExit(f"ERROR: Could not read template file '{p}': {ex}")


def iter_daily_files(root: Path) -> list[Path]:
    md = ensure_memory_dir(root)
    files = sorted(md.glob("????-??-??.md"), reverse=True)
    return files


def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    ensure_memory_dir(root)
    d = today_date() if args.date is None else _dt.date.fromisoformat(args.date)
    path = daily_path(root, d)
    template = read_template(args.template)
    ensure_daily_file(path, d, template=template)
    print(path)
    return 0


def cmd_append(args: argparse.Namespace) -> int:
    if not args.message or not args.message.strip():
        raise SystemExit("ERROR: message must be non-empty")

    root = Path(args.root).resolve()
    ensure_memory_dir(root)
    d = today_date() if args.date is None else _dt.date.fromisoformat(args.date)
    path = daily_path(root, d)
    ensure_daily_file(path, d, template=None)

    line = f"- {now_hhmm()} {args.message.rstrip()}\n"
    try:
        with path.open("a", encoding="utf-8") as f:
            f.write(line)
    except OSError as ex:
        raise SystemExit(f"ERROR: Could not append to '{path}': {ex}")

    print(path)
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    files = iter_daily_files(root)
    for p in files[: args.n]:
        print(p.name)
    return 0


def take_first_lines(text: str, n: int) -> list[str]:
    return text.splitlines()[:n]


def extract_summary_lines(text: str) -> list[str]:
    lines = take_first_lines(text, 20)
    out: list[str] = []
    for ln in lines:
        s = ln.strip("\n")
        if any(k in s for k in KEYWORDS):
            out.append(s)
        elif s.lstrip().startswith("-"):
            out.append(s)
    # de-dup while preserving order
    seen: set[str] = set()
    uniq: list[str] = []
    for ln in out:
        if ln not in seen:
            uniq.append(ln)
            seen.add(ln)
    return uniq


def cmd_summary(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    files = iter_daily_files(root)
    if not files:
        eprint("No daily files found under ./memory")
        return 1

    count = 0
    for p in files[: args.n]:
        try:
            text = p.read_text(encoding="utf-8")
        except OSError as ex:
            eprint(f"WARN: Could not read '{p}': {ex}")
            continue

        lines = extract_summary_lines(text)
        if not lines:
            continue
        print(p.stem)
        for ln in lines[: args.max_lines]:
            print(f"  {ln}")
        count += 1

    if count == 0:
        eprint("No matching summary lines found (TODO/FIXME or bullets in first 20 lines).")
        return 1

    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="clawd-daily",
        description="Manage daily memory logs under ./memory/YYYY-MM-DD.md",
    )
    p.add_argument(
        "--root",
        default=os.getcwd(),
        help="Workspace root (default: current directory)",
    )

    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create today's daily file (if missing)")
    p_init.add_argument("--template", help="Path to template file to include")
    p_init.add_argument("--date", help="Override date (YYYY-MM-DD)")
    p_init.set_defaults(func=cmd_init)

    p_app = sub.add_parser("append", help="Append a timestamped bullet to today's file")
    p_app.add_argument("message", nargs="+", help="Message to append")
    p_app.add_argument("--date", help="Override date (YYYY-MM-DD)")
    p_app.set_defaults(func=cmd_append)

    p_list = sub.add_parser("list", help="List latest daily files")
    p_list.add_argument("-n", type=int, default=7, help="How many files to list")
    p_list.set_defaults(func=cmd_list)

    p_sum = sub.add_parser("summary", help="Print summary lines for the latest files")
    p_sum.add_argument("-n", type=int, default=3, help="How many files to scan")
    p_sum.add_argument(
        "--max-lines", type=int, default=12, help="Max lines to print per file"
    )
    p_sum.set_defaults(func=cmd_summary)

    return p


def main(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # Normalize message list into string.
    if getattr(args, "cmd", None) == "append":
        args.message = " ".join(args.message)

    try:
        return int(args.func(args))
    except ValueError as ex:
        raise SystemExit(f"ERROR: {ex}")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
