import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mvps/resource-inventory/src"))
import resource_inventory as inv


class ResourceInventoryTests(unittest.TestCase):
    def test_normalizes_and_aggregates(self):
        report = inv.summarize([("python3.12", 10), ("PYTHONW.EXE", 20),
                                ("node.exe", 30), ("unrecognized", 100)])
        self.assertEqual(report["status"], "OK")
        self.assertEqual(report["families"]["python"],
                         {"count": 2, "observed_rss_bytes": 30, "rss_samples_missing": 0})
        self.assertEqual(set(report["families"]), {"python", "node"})

    def test_missing_memory_distinguished_from_zero(self):
        report = inv.summarize([("python", None), ("python", 0), ("python", -1)])
        self.assertEqual(report["status"], "PARTIAL")
        self.assertEqual(report["families"]["python"]["rss_samples_missing"], 2)
        self.assertEqual(report["families"]["python"]["count"], 3)

    def test_missing_name_fails_closed(self):
        self.assertIsNone(inv.summarize([("python", 1), (None, 2)])["families"])

    def test_bound_and_invalid_limit(self):
        self.assertIsNone(inv.summarize([("python", 1), ("node", 2)], limit=1)["families"])
        with self.assertRaises(ValueError):
            inv.summarize([], limit=0)

    def test_no_private_process_names_or_identifiers(self):
        result = inv.summarize([("unrecognized-private-service", 99)])
        self.assertEqual(result["families"], {})
        self.assertEqual(set(result), {"schema", "taken_utc", "status", "issues", "families"})

    def test_missing_optional_dependency(self):
        with patch.dict(sys.modules, {"psutil": None}):
            self.assertEqual(inv.collect()["issues"], ["PSUTIL_UNAVAILABLE"])


if __name__ == "__main__":
    unittest.main()
