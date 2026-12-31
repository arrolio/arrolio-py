"""SOTA 2027 typed surface and provenance verification tests."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

import pytest

import arrolio
from arrolio import ConformanceProfile, DiagnosticsReport, ProvenanceError

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _manifest() -> dict:
    payload = {
        "claim_generator": "arrolio-ruby/0.1.39",
        "issuer": "Test Issuer",
        "timestamp": "2026-01-02T03:04:05Z",
        "actions": [{"action": "c2pa.created"}],
        "asset_hash": {"alg": "sha256", "hash": "a" * 64},
    }
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    payload["manifest_id"] = hashlib.sha256(canonical).hexdigest()
    return payload


def _fake_pdf(manifest: dict) -> bytes:
    body = json.dumps(manifest, sort_keys=True).encode("utf-8")
    return (
        b"%PDF-2.0\n1 0 obj\n<< /Type /EmbeddedFile >>\nstream\n"
        + body
        + b"\nendstream\nendobj\n%%EOF\n"
    )


def test_conformance_profiles_are_exposed() -> None:
    assert arrolio.conformance_profiles() == (
        "pdfa4",
        "pdfa4f",
        "pdfa4e",
        "pdfua2",
        "wtpdf1r",
        "wtpdf1a",
    )
    assert ConformanceProfile.PDF_UA_2.value == "pdfua2"


def test_diagnostics_report_groups_severities() -> None:
    report = DiagnosticsReport(
        diagnostics=(
            arrolio.Diagnostic(code="ARO-CSS-001", severity="warning", message="warn"),
            arrolio.Diagnostic(code="ARO-PSM-001", severity="error", message="err"),
        )
    )
    assert len(report) == 2
    assert [item.code for item in report.errors] == ["ARO-PSM-001"]
    assert [item.code for item in report.warnings] == ["ARO-CSS-001"]


def test_extract_manifest_roundtrip() -> None:
    manifest = _manifest()
    extracted = arrolio.extract_manifest(_fake_pdf(manifest))
    assert extracted["issuer"] == "Test Issuer"
    assert extracted["manifest_id"] == manifest["manifest_id"]


def test_missing_and_malformed_manifest_raise_typed_error() -> None:
    with pytest.raises(ProvenanceError, match="no provenance manifest"):
        arrolio.extract_manifest(b"%PDF-2.0\n%%EOF\n")
    broken = b"%PDF-2.0\n/arrolio-provenance.json\n%%EOF\n"
    with pytest.raises(ProvenanceError, match="malformed"):
        arrolio.extract_manifest(broken)
    assert issubclass(ProvenanceError, arrolio.ArrolioError)


def test_unsigned_manifest_is_invalid_and_manifest_id_checked() -> None:
    manifest = _manifest()
    result = arrolio.verify_provenance(_fake_pdf(manifest))
    assert result.signed is False
    assert result.signature_valid is False
    assert result.manifest_id_valid is True
    assert result.valid is False
    assert "manifest is unsigned" in result.errors

    bad = _manifest()
    bad["manifest_id"] = "0" * 64
    invalid_id = arrolio.verify_provenance(_fake_pdf(bad))
    assert invalid_id.manifest_id_valid is False
    assert "manifest_id does not match payload" in invalid_id.errors


def test_signed_manifest_with_invalid_signature_is_reported() -> None:
    manifest = _manifest()
    manifest["signature"] = {
        "alg": "RS256",
        "certificate": base64.b64encode(b"not-a-certificate").decode("ascii"),
        "signature": base64.b64encode(b"not-a-signature").decode("ascii"),
    }
    # manifest_id covers the payload before signature; recompute for this manifest
    unsigned = {
        key: value for key, value in manifest.items() if key not in {"signature", "manifest_id"}
    }
    canonical = json.dumps(
        unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    manifest["manifest_id"] = hashlib.sha256(canonical).hexdigest()
    result = arrolio.verify_provenance(_fake_pdf(manifest))
    assert result.signed is True
    assert result.signature_valid is False
    assert result.valid is False


def test_local_fixture_artifacts_are_deterministic() -> None:
    xml = (FIXTURES / "sample.xml").read_text(encoding="utf-8")
    flavor = arrolio.Flavor.from_directory(FIXTURES, name="sample")
    assert arrolio.layout_json(xml, flavor) == arrolio.layout_json(xml, flavor)
    assert arrolio.pps_json(xml, flavor) == arrolio.pps_json(xml, flavor)
    assert arrolio.render_pdf(xml, flavor) == arrolio.render_pdf(xml, flavor)
