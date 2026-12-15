"""Regression coverage for the shared incident skill's W3C analyzer."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/investigate-website-incident/scripts/analyze_w3c.py"
SPEC = importlib.util.spec_from_file_location("analyze_w3c", SCRIPT)
W3C = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(W3C)


class IncidentW3CTests(unittest.TestCase):
    def test_changing_headers_and_out_of_order_timestamps(self):
        # Logs can arrive out of chronological order and change field layouts.
        # The exclusive end bound and trusted client field guard the case count.
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "incident.log"
            log.write_text(
                "#Fields: date time c-ip sc-status cs-uri-stem time-taken\n"
                "2026-01-01 02:02:00 192.0.2.1 500 /test 12000\n"
                "2026-01-01 02:01:00 192.0.2.2 200 /test 12\n"
                "#Fields: time date sc-status c-ip time-taken cs-uri-stem\n"
                "02:00:00 2026-01-01 403 192.0.2.1 1 /test\n"
                "02:03:00 2026-01-01 200 192.0.2.1 1 /test\n"
                "malformed\n",
                encoding="utf-8",
            )
            result = W3C.analyze(
                [log], W3C.utc("2026-01-01T02:00:00Z"),
                W3C.utc("2026-01-01T02:03:00Z"), "192.0.2.1"
            )
            self.assertEqual(result["matched"], 2)
            self.assertEqual(result["first_utc"], "2026-01-01T02:00:00Z")
            self.assertEqual(result["last_utc"], "2026-01-01T02:02:00Z")
            self.assertEqual(result["status_counts"], {"403": 1, "500": 1})
            self.assertEqual(result["requests_ge_10s"], 1)
            self.assertEqual(result["quality"]["malformed"], 1)


if __name__ == "__main__":
    unittest.main()
