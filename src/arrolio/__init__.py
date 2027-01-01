"""arrolio — Python runtime for the Arrolio paged-media engine.

Layout, diagnostics and PDF/SVG/HTML/EPUB rendering through the arrolio C
ABI (the same Rust engine as the CLI, WebAssembly, Ruby and Rust runtimes).

    import arrolio

    flavor = arrolio.Flavor.from_directory("/path/to/flavor")
    layout = arrolio.layout_json(xml, flavor)
    pdf = arrolio.render_pdf(xml, flavor, conformance="pdfa4")

    with arrolio.Pipeline(flavor, metadata=arrolio.Metadata(title="Sample")) as p:
        layout = p.layout_json(xml)

    pdfs = arrolio.render_many([xml1, xml2, xml3], flavor, workers=4)
"""

from ._ffi import (
    ArrolioError,
    BatchItemError,
    Flavor,
    Metadata,
    Pipeline,
    compile_css,
    content_json,
    detect_dialect,
    diagnostics_json,
    engine_version,
    format_model_language,
    idml_frame_export,
    idml_frame_json,
    idml_frame_pdf,
    idml_frame_roundtrip,
    layout_json,
    layout_many,
    layout_stream_events,
    layout_stream_pdf,
    pps_json,
    render_epub,
    render_epub_reflowable,
    render_fo_pdf,
    render_fo_pdf_report,
    render_html,
    render_html_reflowable,
    render_many,
    render_pdf,
    render_svg_pages,
    render_webpub,
    render_xslt_pdf,
    render_xslt_pdf_report,
    validate_json,
    xslt_transform,
)
from .provenance import ProvenanceError, extract_manifest, verify_provenance
from .types import (
    ConformanceProfile,
    Diagnostic,
    DiagnosticsReport,
    ProvenanceVerification,
    conformance_profiles,
)

try:
    from importlib.metadata import PackageNotFoundError
    from importlib.metadata import version as _version

    __version__ = _version("arrolio")
except PackageNotFoundError:  # running from a source checkout
    __version__ = "0.0.0.dev0"

__all__ = [
    "ArrolioError",
    "BatchItemError",
    "Flavor",
    "Metadata",
    "Pipeline",
    "compile_css",
    "content_json",
    "detect_dialect",
    "diagnostics_json",
    "engine_version",
    "format_model_language",
    "idml_frame_export",
    "idml_frame_json",
    "idml_frame_pdf",
    "idml_frame_roundtrip",
    "layout_json",
    "layout_many",
    "layout_stream_events",
    "layout_stream_pdf",
    "pps_json",
    "render_epub",
    "render_epub_reflowable",
    "render_fo_pdf",
    "render_fo_pdf_report",
    "render_html",
    "render_html_reflowable",
    "render_many",
    "render_pdf",
    "render_svg_pages",
    "render_webpub",
    "render_xslt_pdf",
    "render_xslt_pdf_report",
    "validate_json",
    "xslt_transform",
    "ConformanceProfile",
    "Diagnostic",
    "DiagnosticsReport",
    "ProvenanceError",
    "ProvenanceVerification",
    "conformance_profiles",
    "extract_manifest",
    "verify_provenance",
    "__version__",
]
