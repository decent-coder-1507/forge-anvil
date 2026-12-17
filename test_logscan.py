import json
import tempfile
import unittest
from pathlib import Path

import logscan

SAMPLES = Path(__file__).parent / "samples"


class LogscanTest(unittest.TestCase):
    def test_parses_a_line(self):
        m = logscan.LINE_RE.match("2026-11-30 09:16:44,903 ERROR api.users: timeout after 30s (id=42)")
        self.assertEqual((m["level"], m["logger"], m["msg"]), ("ERROR", "api.users", "timeout after 30s (id=42)"))

    def test_numbers_are_masked_so_messages_group(self):
        self.assertEqual(logscan.normalise("timeout after 30s (id=42)"), logscan.normalise("timeout after 30s (id=97)"))

    def test_summary_of_samples(self):
        r = logscan.summarise(SAMPLES, top=2)
        self.assertEqual(r["files"], 2)
        self.assertEqual(r["unparsed_lines"], 1)  # the print() line; blank lines are skipped
        self.assertEqual(r["levels"], {"INFO": 4, "ERROR": 4, "WARNING": 1, "CRITICAL": 1, "DEBUG": 1})
        self.assertEqual([e["count"] for e in r["top_errors"]], [2, 2])
        self.assertEqual(sorted(r["per_file"]), ["api.log", "jobs.log"])

    def test_cli_writes_json_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.json"
            self.assertEqual(logscan.main([str(SAMPLES), "--top", "1", "--out", str(out)]), 0)
            self.assertEqual(len(json.loads(out.read_text(encoding="utf-8"))["top_errors"]), 1)

    def test_cli_rejects_a_missing_folder(self):
        with self.assertRaises(SystemExit):
            logscan.parse_args(["does-not-exist"])


if __name__ == "__main__":
    unittest.main()
