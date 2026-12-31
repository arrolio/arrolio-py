"""Extraction and verification of Arrolio provenance manifests in PDFs.

The manifest is the deterministic C2PA-style JSON file
``arrolio-provenance.json`` embedded as an associated file. Verification
uses the Python standard library and, when available on PATH, the
``openssl`` CLI for the detached signature (RSA/EC/EdDSA).
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from ._ffi import ArrolioError
from .types import ProvenanceVerification


class ProvenanceError(ArrolioError):
    """Raised when a PDF has no readable provenance manifest."""


def _candidate_streams(pdf: bytes) -> list[bytes]:
    """Yields candidate embedded stream payloads that look like JSON."""
    candidates: list[bytes] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf, re.S):
        data = match.group(1)
        if b'"claim_generator"' in data:
            candidates.append(data)
            continue
        try:
            import zlib

            inflated = zlib.decompress(data)
        except Exception:
            continue
        if b'"claim_generator"' in inflated:
            candidates.append(inflated)
    return candidates


def extract_manifest(pdf: bytes | bytearray | str | Path) -> dict[str, Any]:
    """Extracts the embedded ``arrolio-provenance.json`` manifest.

    Accepts PDF bytes, a path, or a str of PDF bytes. Raises
    :class:`ProvenanceError` when the manifest is missing or malformed.
    """
    if isinstance(pdf, Path):
        raw = pdf.read_bytes()
    elif isinstance(pdf, str):
        raw = Path(pdf).read_bytes() if Path(pdf).is_file() else pdf.encode("latin-1")
    else:
        raw = bytes(pdf)
    for candidate in _candidate_streams(raw):
        text = candidate.decode("utf-8", "replace")
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end < start:
            continue
        try:
            manifest = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            continue
        if isinstance(manifest, dict) and "claim_generator" in manifest:
            return manifest
    if b"arrolio-provenance.json" in raw:
        raise ProvenanceError("malformed provenance manifest in PDF")
    raise ProvenanceError("no provenance manifest found in PDF")


def _canonical_json(value: Any) -> bytes:
    """Deterministic compact JSON (sorted keys, UTF-8)."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def _verify_openssl(payload: bytes, signature: dict[str, Any]) -> bool:
    openssl = shutil.which("openssl")
    if openssl is None:
        return False
    try:
        cert_der = base64.b64decode(signature["certificate"])
        sig_der = base64.b64decode(signature["signature"])
    except (KeyError, ValueError):
        return False
    with tempfile.TemporaryDirectory(prefix="arrolio-prov-") as directory:
        root = Path(directory)
        cert = root / "cert.pem"
        pem = "-----BEGIN CERTIFICATE-----\n" + base64.encodebytes(cert_der).decode() + (
            "-----END CERTIFICATE-----\n"
        )
        cert.write_text(pem, encoding="ascii")
        pubkey = subprocess.run(
            [openssl, "x509", "-pubkey", "-noout", "-in", str(cert)],
            capture_output=True,
            check=False,
        )
        if pubkey.returncode != 0:
            return False
        (root / "pub.pem").write_bytes(pubkey.stdout)
        (root / "sig.bin").write_bytes(sig_der)
        (root / "payload.bin").write_bytes(payload)
        result = subprocess.run(
            [
                openssl,
                "dgst",
                "-sha256",
                "-verify",
                str(root / "pub.pem"),
                "-signature",
                str(root / "sig.bin"),
                str(root / "payload.bin"),
            ],
            capture_output=True,
            check=False,
        )
        return result.returncode == 0


def _manifest_id_valid(manifest: dict[str, Any]) -> bool:
    manifest_id = manifest.get("manifest_id")
    if not isinstance(manifest_id, str) or not manifest_id:
        return False
    payload = {key: value for key, value in manifest.items() if key != "manifest_id"}
    return hashlib.sha256(_canonical_json(payload)).hexdigest() == manifest_id


def verify_provenance(pdf: bytes | bytearray | str | Path) -> ProvenanceVerification:
    """Verifies the embedded provenance manifest.

    Missing/malformed manifests raise :class:`ProvenanceError`. A signature
    mismatch, unsigned manifest or manifest-id mismatch is reported as an
    invalid :class:`ProvenanceVerification`.
    """
    manifest = extract_manifest(pdf)
    signature = manifest.get("signature")
    signed = isinstance(signature, dict)
    payload_without_signature = {
        key: value for key, value in manifest.items() if key != "signature"
    }
    signature_valid = False
    if isinstance(signature, dict):
        signature_valid = _verify_openssl(
            _canonical_json(payload_without_signature), signature
        )
    manifest_id_valid = _manifest_id_valid(manifest)
    errors: list[str] = []
    if not signed:
        errors.append("manifest is unsigned")
    elif not signature_valid:
        errors.append("manifest signature is invalid")
    if not manifest_id_valid:
        errors.append("manifest_id does not match payload")
    return ProvenanceVerification(
        manifest=manifest,
        signed=signed,
        signature_valid=signature_valid,
        manifest_id_valid=manifest_id_valid,
        issuer=str(manifest.get("issuer", "")),
        timestamp=str(manifest.get("timestamp", "")),
        errors=tuple(errors),
    )
