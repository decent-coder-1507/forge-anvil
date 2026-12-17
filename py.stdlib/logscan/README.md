# logscan: summarise a folder of log files

Concept: `py.stdlib`. FORGE mission: Mon 30 Nov 2026 (caught up). Uses only the standard library.

```
python logscan.py samples --top 3 -v
python logscan.py samples --out report.json
python -m unittest -v
```

It finds every `*.log` file under a folder and reports:

- the count for each log level
- the most common ERROR and CRITICAL messages, with numbers masked so `id=42` and `id=97` group together
- per-file counts
- how many lines didn't match the log format

## Which module does what

| Module | Used for |
| :-- | :-- |
| `pathlib` | `Path.rglob("*.log")` to find files, `relative_to` for readable names, `write_text` for the report |
| `re` | a compiled pattern with named groups (`m["level"]`) to parse lines; a second pattern masks numbers |
| `collections` | `Counter.most_common()` for levels and top errors; `defaultdict(Counter)` for per-file stats |
| `json` | `json.dumps(..., indent=2)` for the report |
| `logging` | a module logger; `-v` / `-vv` switch between WARNING, INFO and DEBUG |
| `argparse` | positional folder, `--top`, `--out`, a counted `-v`, and `p.error()` for bad input |

## What I got wrong or learned

- **The `logging.basicConfig` call has to come before the first log call.** If it doesn't, the root logger is set up with default settings and the later call does nothing.
- **`\b\d+\b` doesn't mask `30s`.** There is no word boundary between `0` and `s`. That's fine here, because the timeout really is constant.
- **Two ways to read a regex group.** `m["level"]` (Python 3.6+) reads the same as `m.group("level")`, and is shorter.
- **`Counter` already works with `json.dumps`, because it is a dict subclass.** I still build `dict(levels.most_common())`, so the report lists levels from most to least common, not in first-seen order.
- **Reading files safely.** I open them with `encoding="utf-8", errors="replace"`, so one bad byte can't crash a whole scan.
- **Logging instead of printing.** Bad lines are logged at DEBUG instead of being printed, so stdout stays pure JSON and can be piped.
