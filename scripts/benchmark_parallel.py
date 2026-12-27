#!/usr/bin/env python3
"""Parallel batch benchmark for the arrolio Python runtime.

Renders N copies of the sample document through one loaded pipeline:
sequentially (one ``render_pdf`` call per document), then through
``render_many`` at 1, 4 and 8 workers. Prints a JSON report with the median
seconds per path, documents per second, and whether every path produced
byte-identical output.

    python3 scripts/benchmark_parallel.py [N] [RUNS]
"""

from __future__ import annotations

import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

import arrolio

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
WORKERS = (1, 4, 8)


def median_seconds(run, runs: int) -> float:
    times = []
    for _ in range(runs):
        started = time.perf_counter()
        run()
        times.append(time.perf_counter() - started)
    return statistics.median(times)


def main(argv: list[str]) -> int:
    documents = int(argv[1]) if len(argv) > 1 else 200
    runs = int(argv[2]) if len(argv) > 2 else 5
    flavor = arrolio.Flavor.from_directory(FIXTURES, name="sample")
    xmls = [(FIXTURES / "sample.xml").read_text(encoding="utf-8")] * documents

    results = {}
    outputs = {}
    with arrolio.Pipeline(flavor) as pipeline:
        paths = {
            "sequential": lambda: [pipeline.render_pdf(xml) for xml in xmls],
            **{
                f"render_many_{workers}": (
                    lambda workers=workers: pipeline.render_pdf_many(
                        xmls, workers=workers
                    )
                )
                for workers in WORKERS
            },
        }
        for name, run in paths.items():
            outputs[name] = run()  # warm-up, also the identity check
            seconds = median_seconds(run, runs)
            results[name] = {
                "median_s": round(seconds, 4),
                "docs_per_second": round(documents / seconds, 1) if seconds else None,
                "bytes": len(outputs[name][0]),
            }

    reference = outputs["sequential"]
    report = {
        "tool": "arrolio-python-parallel-benchmark",
        "arrolio": arrolio.engine_version(),
        "python": platform.python_version(),
        "cpus": os.cpu_count(),
        "documents": documents,
        "runs": runs,
        "results": results,
        "identical_across_workers": all(
            output == reference for output in outputs.values()
        ),
    }
    print(json.dumps(report, indent=2))
    return 0 if report["identical_across_workers"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
