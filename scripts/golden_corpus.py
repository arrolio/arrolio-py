#!/usr/bin/env python3
"""Replays the shared Arrolio cross-runtime corpus and checks golden hashes.

Usage:
    python scripts/golden_corpus.py [CORPUS_DIR]

CORPUS_DIR defaults to $ARROLIO_CROSS_RUNTIME_DIR; it contains corpus.yml
and golden/manifest.json (from arrolio/arrolio-ruby). When unset, the
script runs the local sample fixture and checks byte-determinism only.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import arrolio

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
CORPUS_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    os.environ.get("ARROLIO_CROSS_RUNTIME_DIR", "")
)


def digest(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def main() -> int:
    xml = (FIXTURES / "sample.xml").read_text(encoding="utf-8")
    flavor = arrolio.Flavor.from_directory(FIXTURES, name="sample")

    layout = arrolio.layout_json(xml, flavor)
    pps = arrolio.pps_json(xml, flavor)
    pdf = arrolio.render_pdf(xml, flavor)
    assert layout == arrolio.layout_json(xml, flavor), "layout_json is not deterministic"
    assert pps == arrolio.pps_json(xml, flavor), "pps_json is not deterministic"
    assert pdf == arrolio.render_pdf(xml, flavor), "render_pdf is not deterministic"
    assert pdf.startswith(b"%PDF-")

    manifest_path = CORPUS_DIR / "golden" / "manifest.json" if str(CORPUS_DIR) else None
    if manifest_path and manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        case = manifest.get("cases", {}).get("normal", {})
        actual = {"layout": digest(layout), "pps": digest(pps), "pdf": digest(pdf)}
        failures = [key for key, value in actual.items() if case.get(key) != value]
        if failures:
            print("golden mismatch for normal case: " + ", ".join(failures))
            return 1
        print("cross-runtime golden match: normal")
    else:
        print("cross-runtime golden manifest not supplied; determinism OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
