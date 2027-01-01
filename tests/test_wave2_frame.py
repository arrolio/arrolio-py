"""Tests for the wave-2 FO-XML -> PDF and IDML frame bindings."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import arrolio

IDML = Path(__file__).resolve().parent / "fixtures" / "idml" / "designcraft_threaded_story.idml"

FO = """<fo:root xmlns:fo="http://www.w3.org/1999/XSL/Format">
  <fo:layout-master-set>
    <fo:simple-page-master master-name="A4" page-width="210mm" page-height="297mm" margin="20mm">
      <fo:region-body/>
    </fo:simple-page-master>
  </fo:layout-master-set>
  <fo:page-sequence master-reference="A4">
    <fo:flow flow-name="xsl-region-body">
      <fo:block font-family="Times-Roman" font-size="11pt">Python FO PDF</fo:block>
    </fo:flow>
  </fo:page-sequence>
</fo:root>
"""


def test_fo_pdf_renders_and_reports_deterministically() -> None:
    options = {
        "metadata": arrolio.Metadata(title="Python FO"),
        "profile": "pdf",
    }
    pdf = arrolio.render_fo_pdf(FO, **options)
    assert pdf.startswith(b"%PDF-")
    assert arrolio.render_fo_pdf(FO, **options) == pdf
    report = json.loads(arrolio.render_fo_pdf_report(FO, **options))
    assert report["pages"] == 1
    assert report["profile"] == "pdf"
    assert report["pdf_sha256"] == hashlib.sha256(pdf).hexdigest()
    assert report["diagnostics"]


def test_fo_pdf_rejects_unknown_profile() -> None:
    import pytest

    with pytest.raises(arrolio.ArrolioError, match="unsupported FO output profile"):
        arrolio.render_fo_pdf(FO, profile="bogus")


def test_idml_frame_import_export_render_roundtrip() -> None:
    data = IDML.read_bytes()
    frame_json = arrolio.idml_frame_json(data)
    frame = json.loads(frame_json)
    assert frame["schema"] == "arrolio.frame_document"
    story = frame["stories"][0]
    assert story["paragraphs"][0]["inlines"][0]["text"] == (
        "Threaded frame one text with a note"
    )
    assert story["notes"][0]["id"] == "fn1"

    exported = arrolio.idml_frame_export(frame_json)
    assert exported.startswith(b"PK\x03\x04")
    again = arrolio.idml_frame_export(frame_json)
    assert exported == again
    roundtrip = json.loads(arrolio.idml_frame_roundtrip(frame_json))
    assert roundtrip["stories"][0]["paragraphs"][0]["inlines"][0]["text"] == (
        "Threaded frame one text with a note"
    )

    pdf = arrolio.idml_frame_pdf(data)
    assert pdf.startswith(b"%PDF-")
    assert arrolio.idml_frame_pdf(data) == pdf
