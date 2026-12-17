"""logscan: summarise a folder of log files using only the Python standard library.

Modules practised:
  pathlib     find *.log files recursively and read them
  re          parse each line into timestamp, level, logger and message
  collections Counter for level counts and top messages, defaultdict for per-file stats
  json        write the summary as a report
  logging     report progress and bad lines without print()
  argparse    the command-line interface

Usage:
  python logscan.py samples --top 3 --out report.json -v
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from collections import Counter, defaultdict
from pathlib import Path

log = logging.getLogger("logscan")

# 2026-11-30 09:15:02,481 ERROR api.users: timeout after 30s (id=42)
LINE_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?:,\d{3})?\s+"
    r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL)\s+"
    r"(?P<logger>[\w.]+):\s+(?P<msg>.*)$"
)
# Numbers and ids vary between otherwise identical messages; mask them so they group together.
VARIABLE_RE = re.compile(r"\b\d+(?:\.\d+)?\b|0x[0-9a-f]+", re.IGNORECASE)


def normalise(message: str) -> str:
    return VARIABLE_RE.sub("<n>", message)


def scan_file(path: Path, levels: Counter, problems: Counter, per_file: defaultdict) -> int:
    """Read one file, update the counters, return the number of lines that did not parse."""
    bad = 0
    with path.open(encoding="utf-8", errors="replace") as fh:
        for lineno, raw in enumerate(fh, start=1):
            line = raw.rstrip("\n")
            if not line.strip():
                continue
            m = LINE_RE.match(line)
            if not m:
                bad += 1
                log.debug("%s:%d does not match the log format: %r", path.name, lineno, line[:80])
                continue
            level = m["level"]
            levels[level] += 1
            per_file[path.name][level] += 1
            if level in ("ERROR", "CRITICAL"):
                problems[normalise(m["msg"])] += 1
    return bad


def summarise(folder: Path, top: int) -> dict:
    files = sorted(folder.rglob("*.log"))
    if not files:
        log.warning("no .log files under %s", folder)
    levels: Counter = Counter()
    problems: Counter = Counter()
    per_file: defaultdict = defaultdict(Counter)
    unparsed = 0
    for path in files:
        log.info("scanning %s", path.relative_to(folder))
        unparsed += scan_file(path, levels, problems, per_file)
    return {
        "folder": folder.as_posix(),
        "files": len(files),
        "lines": sum(levels.values()),
        "unparsed_lines": unparsed,
        "levels": dict(levels.most_common()),
        "top_errors": [{"message": msg, "count": n} for msg, n in problems.most_common(top)],
        "per_file": {name: dict(c) for name, c in sorted(per_file.items())},
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Summarise a folder of log files.")
    p.add_argument("folder", type=Path, help="folder to scan (searched recursively for *.log)")
    p.add_argument("--top", type=int, default=5, help="how many top error messages to keep (default 5)")
    p.add_argument("--out", type=Path, help="write the JSON report here instead of stdout")
    p.add_argument("-v", "--verbose", action="count", default=0, help="-v for progress, -vv for bad lines")
    args = p.parse_args(argv)
    if not args.folder.is_dir():
        p.error(f"not a folder: {args.folder}")
    if args.top < 1:
        p.error("--top must be at least 1")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    level = [logging.WARNING, logging.INFO, logging.DEBUG][min(args.verbose, 2)]
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")
    report = summarise(args.folder, args.top)
    text = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
        log.info("report written to %s", args.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
