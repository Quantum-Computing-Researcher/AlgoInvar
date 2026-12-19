"""Archived hardware counts must reproduce the metrics stored beside them."""

import json
import os
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import verify_archived

FEZ = os.path.join(
    PROJECT_ROOT, "01_algoinvar_n4_hardware_baseline", "results_fez", "hardware_run", "ibm_fez_results.json"
)


class TestVerifyArchived(unittest.TestCase):
    def test_all_archived_results_reproduce(self):
        self.assertEqual(verify_archived.main([]), 0)

    def test_tampered_metric_is_detected(self):
        with open(FEZ, encoding="utf-8") as f:
            report = json.load(f)
        report["hardware"]["metrics"]["vqe_particle_l2"]["mean_N"] = 2.0
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "tampered.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(report, f)
            checked, mismatches = verify_archived.verify_file(path)
        self.assertGreater(checked, 0)
        self.assertEqual(len(mismatches), 1)


if __name__ == "__main__":
    unittest.main()
