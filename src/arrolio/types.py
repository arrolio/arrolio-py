"""Typed value objects for the SOTA 2027 Arrolio surface."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ConformanceProfile(str, Enum):
    """PDF conformance profiles accepted by ``conformance=`` options."""

    PDF_A_4 = "pdfa4"
    PDF_A_4F = "pdfa4f"
    PDF_A_4E = "pdfa4e"
    PDF_UA_2 = "pdfua2"
    WTPDF_1_REUSE = "wtpdf1r"
    WTPDF_1_ACCESSIBILITY = "wtpdf1a"


@dataclass(frozen=True)
class Diagnostic:
    """One typed engine diagnostic extracted from ``diagnostics_json``."""

    code: str
    severity: str = "warning"
    message: str = ""
    source: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DiagnosticsReport:
    """Parsed ``arrolio.diagnostics`` document."""

    diagnostics: tuple[Diagnostic, ...] = ()

    @property
    def errors(self) -> tuple[Diagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "error")

    @property
    def warnings(self) -> tuple[Diagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity == "warning")

    def __len__(self) -> int:
        return len(self.diagnostics)


@dataclass(frozen=True)
class ProvenanceVerification:
    """Result of verifying an embedded provenance manifest."""

    manifest: dict[str, Any]
    signed: bool
    signature_valid: bool
    manifest_id_valid: bool
    issuer: str = ""
    timestamp: str = ""
    errors: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        return self.signed and self.signature_valid and self.manifest_id_valid and not self.errors


def conformance_profiles() -> tuple[str, ...]:
    """Returns the supported PDF conformance profile identifiers."""
    return tuple(profile.value for profile in ConformanceProfile)
