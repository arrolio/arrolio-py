"""Tests for the arrolio.layout_stream v1 binding.

The stream golden corpus is shared with the Rust, Ruby and TypeScript suites.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import arrolio

STREAM = Path(__file__).resolve().parent / "fixtures" / "stream"
FLAVOR_DIR = STREAM / "flavor"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_stream_events_match_rust_golden() -> None:
    events = _read(STREAM / "events.jsonl")
    golden = _read(STREAM / "golden" / "page_events.jsonl")
    manifest = json.loads(_read(STREAM / "golden" / "manifest.json"))
    assert arrolio.layout_stream_events(events, FLAVOR_DIR) == golden
    flavor = arrolio.Flavor.from_directory(FLAVOR_DIR)
    assert arrolio.layout_stream_events(events, flavor) == golden
    pdf = arrolio.layout_stream_pdf(events, FLAVOR_DIR)
    assert pdf.startswith(b"%PDF-")
    assert hashlib.sha256(pdf).hexdigest() == manifest["pdf_sha256"]


def test_stream_events_report_typed_errors() -> None:
    with pytest.raises(arrolio.ArrolioError, match="stream"):
        arrolio.layout_stream_events("not json", FLAVOR_DIR)
