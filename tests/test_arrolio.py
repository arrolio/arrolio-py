"""Behavioural tests for the arrolio Python runtime (C ABI over ctypes).

The flavor fixtures live beside this file under ``fixtures/``; the tests
are replayed by the PyPI audit job against the published wheel.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import arrolio
from arrolio import ArrolioError, BatchItemError, Flavor, Metadata, Pipeline

FIXTURES = Path(__file__).resolve().parent / "fixtures"
FLAVOR_DIR = FIXTURES


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def xml() -> str:
    return _read(FIXTURES / "sample.xml")


@pytest.fixture(scope="module")
def flavor() -> Flavor:
    return Flavor.from_directory(FLAVOR_DIR, name="sample")


def test_engine_version() -> None:
    assert arrolio.engine_version()
    assert arrolio.__version__


def test_flavor_value_object(flavor: Flavor) -> None:
    assert flavor.name == "sample"
    assert flavor.layout_spec
    assert flavor.adapter_rules
    assert flavor.flow_rules
    rebuilt = Flavor(
        name=flavor.name,
        layout_spec=flavor.layout_spec,
        adapter_rules=flavor.adapter_rules,
        flow_rules=flavor.flow_rules,
    )
    assert rebuilt == flavor


def test_metadata_entries() -> None:
    metadata = Metadata(title="Sample", lang="en", author="Arrolio", extra={"edition": "1"})
    assert metadata.entries() == {
        "title": "Sample",
        "lang": "en",
        "author": "Arrolio",
        "edition": "1",
    }
    assert Metadata().entries() == {}


def test_one_shot_artifacts(xml: str, flavor: Flavor) -> None:
    layout = arrolio.layout_json(xml, flavor)
    assert '"schema": "arrolio.psm"' in layout

    pps = arrolio.pps_json(xml, flavor)
    assert pps.strip()

    diagnostics = arrolio.diagnostics_json(xml, flavor)
    assert "arrolio.diagnostics" in diagnostics

    content = arrolio.content_json(xml, flavor)
    assert "arrolio.content" in content

    pdf = arrolio.render_pdf(xml, flavor)
    assert pdf.startswith(b"%PDF-")

    svgs = arrolio.render_svg_pages(xml, flavor)
    assert isinstance(svgs, list) and svgs
    assert "<svg" in svgs[0]

    html = arrolio.render_html(xml, flavor)
    assert "<html" in html

    epub = arrolio.render_epub(xml, flavor)
    assert epub.startswith(b"PK")


def test_flavor_directory_path(xml: str) -> None:
    layout = arrolio.layout_json(xml, str(FLAVOR_DIR), strict=False, metadata=Metadata(lang="en"))
    assert '"schema": "arrolio.psm"' in layout


def test_pipeline_handle_matches_one_shot(xml: str, flavor: Flavor) -> None:
    metadata = Metadata(title="Sample")
    with Pipeline(flavor, metadata=metadata) as pipeline:
        assert pipeline.layout_json(xml) == arrolio.layout_json(
            xml, flavor, metadata=metadata
        )
        assert pipeline.render_pdf(xml).startswith(b"%PDF-")
        assert pipeline.render_svg_pages(xml)
        assert "arrolio.pps" in pipeline.pps_json(xml)
        assert "arrolio.diagnostics" in pipeline.diagnostics_json(xml)
        assert "arrolio.content" in pipeline.content_json(xml)
        assert "<html" in pipeline.render_html(xml)
        assert pipeline.render_epub(xml).startswith(b"PK")
    with pytest.raises(ArrolioError):
        pipeline.layout_json(xml)


def test_options_validation_and_errors(xml: str, flavor: Flavor) -> None:
    with pytest.raises(ArrolioError) as excinfo:
        arrolio.render_pdf(xml, flavor, conformance="pdfx")
    assert "conformance" in str(excinfo.value)

    with pytest.raises(TypeError):
        arrolio.layout_json(xml, 42)  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        arrolio.layout_json(xml, flavor, metadata=[1])  # type: ignore[arg-type]

    with pytest.raises(ArrolioError):
        arrolio.layout_json(xml, "/nonexistent/arrolio-flavor")

    with pytest.raises(ArrolioError):
        Pipeline("/nonexistent/arrolio-flavor")

    with pytest.raises(ArrolioError):
        arrolio.layout_json(xml, Flavor(layout_spec="not: [valid", adapter_rules="", flow_rules=""))


def test_conformance_option(xml: str, flavor: Flavor) -> None:
    pdf = arrolio.render_pdf(xml, flavor, conformance="pdfa4")
    assert pdf.startswith(b"%PDF-")
    assert b"pdfaid" in pdf


def test_model_language_and_validation() -> None:
    assert arrolio.detect_dialect("psm\n") == "psm"
    assert arrolio.detect_dialect("  # note\npps\n") == "pps"
    with pytest.raises(ArrolioError):
        arrolio.detect_dialect("not-a-dialect")

    summary = arrolio.validate_json(
        '{"schema": "arrolio.content", "schema_version": "0.1.0", "meta": {}, "body": []}'
    )
    assert summary == {
        "schema": "arrolio.content",
        "schema_version": "0.1.0",
        "kind": "content",
    }


def test_batch_matches_single_calls(xml: str, flavor: Flavor) -> None:
    xmls = [xml] * 6
    single_layout = arrolio.layout_json(xml, flavor)
    single_pdf = arrolio.render_pdf(xml, flavor)

    assert arrolio.layout_many(xmls, flavor, workers=1) == [single_layout] * 6
    assert arrolio.layout_many(xmls, flavor, workers=4) == [single_layout] * 6
    assert arrolio.render_many(xmls, flavor, workers=1) == [single_pdf] * 6
    assert arrolio.render_many(xmls, flavor, workers=4) == [single_pdf] * 6
    assert arrolio.render_many(xmls, flavor) == [single_pdf] * 6

    with Pipeline(flavor) as pipeline:
        assert pipeline.layout_json_many(xmls, workers=4) == [single_layout] * 6
        assert pipeline.render_pdf_many(xmls, workers=4) == [single_pdf] * 6

    assert arrolio.layout_many([], flavor) == []
    assert arrolio.render_many([], flavor) == []
    assert arrolio.render_many(iter([xml]), flavor, workers=8) == [single_pdf]


def test_batch_errors_carry_the_document_index(xml: str, flavor: Flavor) -> None:
    for workers in (1, 4):
        with pytest.raises(BatchItemError) as excinfo:
            arrolio.render_many([xml, "<not-xml", xml], flavor, workers=workers)
        assert excinfo.value.index == 1
        assert excinfo.value.code
        assert isinstance(excinfo.value.cause, ArrolioError)
        assert "document 1" in str(excinfo.value)

    with pytest.raises(ValueError):
        arrolio.render_many([xml], flavor, workers=0)


def test_compile_css_returns_layout_spec_and_diagnostics() -> None:
    css = "@page { size: A4; margin: 20mm; } p { font-size: 11pt; }"
    result = arrolio.compile_css(css)
    assert result["layout_spec"]["schema"] == "arrolio.layoutspec"
    assert "body" in result["layout_spec"]["page_masters"]
    assert result["diagnostics"]["diagnostics"] == []
    assert arrolio.compile_css(css) == result

    bad = arrolio.compile_css("p { background: red; }")
    assert bad["diagnostics"]["diagnostics"]


def test_streamed_projections(xml: str, flavor: Flavor) -> None:
    html = arrolio.render_html_reflowable(xml, flavor)
    assert html.startswith("<!DOCTYPE html>")
    assert "position: absolute" not in html

    epub = arrolio.render_epub_reflowable(xml, flavor)
    assert epub.startswith(b"PK")

    manifest = json.loads(arrolio.render_webpub(xml, flavor))
    assert manifest["readingOrder"][0]["href"] == "content.xhtml"

    with Pipeline(flavor) as pipeline:
        assert pipeline.render_html_reflowable(xml) == html
        assert pipeline.render_epub_reflowable(xml) == epub
        assert json.loads(pipeline.render_webpub(xml)) == manifest
