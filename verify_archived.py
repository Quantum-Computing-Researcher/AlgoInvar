"""
AlgoInvar: token-free verification of archived hardware results.

Recomputes every invariant metric from the raw bitstring counts stored in the
archived result JSON files and compares it with the metric recorded next to
them. Needs no IBM account, no QPU time and no simulation.

    python verify_archived.py                 # all archived hardware_run / reverification files
    python verify_archived.py path/to/results.json [...]

Exit code is 0 when every stored metric is reproduced, 1 otherwise.
"""

import glob
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from algoinvar.hardware.ibm_runner import analyze_circuit_results

DEFAULT_GLOBS = [
    "01_algoinvar_n4_hardware_baseline/results_*/*/*_results.json",
    "03_algoinvar_multiwidth_register_scaling/results_scaling_*/*/*_results.json",
]


def _hardware_blocks(report):
    """Yields (label, num_qubits, hardware_dict) for baseline and scaling report layouts."""
    if "results_by_width" in report:
        for n, entry in report["results_by_width"].items():
            if entry.get("hardware"):
                yield f"n={n}", int(n), entry["hardware"]
    elif report.get("hardware"):
        yield f"n={report['num_qubits']}", report["num_qubits"], report["hardware"]


def verify_file(path):
    """Returns (checked, mismatches) where mismatches is a list of readable strings."""
    with open(path, encoding="utf-8") as f:
        report = json.load(f)

    checked, mismatches = 0, []
    for label, n, hw in _hardware_blocks(report):
        # raw_counts is stored in the same order as the metrics dict
        for (name, stored), counts in zip(hw["metrics"].items(), hw["raw_counts"]):
            fresh = analyze_circuit_results(name, counts, n, sum(counts.values()))
            for key, value in stored.items():
                checked += 1
                new = fresh.get(key)
                same = (
                    math.isclose(value, new, rel_tol=1e-9, abs_tol=1e-12)
                    if isinstance(value, float) and isinstance(new, (int, float))
                    else value == new
                )
                if not same:
                    mismatches.append(f"{label} {name}.{key}: stored={value} recomputed={new}")
    return checked, mismatches


def main(argv=None):
    paths = list(argv if argv is not None else sys.argv[1:])
    if not paths:
        for pattern in DEFAULT_GLOBS:
            paths += sorted(glob.glob(os.path.join(ROOT, pattern)))

    failed = False
    for path in paths:
        checked, mismatches = verify_file(path)
        name = os.path.relpath(path, ROOT) if os.path.isabs(path) else path
        if checked == 0:
            print(f"SKIP  {name} (no hardware counts)")
            continue
        print(f"{'FAIL' if mismatches else 'OK  '}  {name} ({checked} metrics)")
        for m in mismatches:
            print(f"      {m}")
        failed = failed or bool(mismatches)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
