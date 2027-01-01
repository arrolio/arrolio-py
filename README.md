# arrolio (Python)

Python runtime for the Arrolio paged-media engine
(https://github.com/arrolio/arrolio-py). The wheel vendors the
`libarrolio` C ABI cdylib built from the pinned `arrolio/arrolio-rs`
engine (libleptris linked statically) and calls it through ctypes — no
compiler or Rust toolchain is needed at install time.

Specifications (RS 1000–1004): https://www.arrolio.org/docs/

```python
import arrolio

flavor = arrolio.Flavor.from_directory("/path/to/flavor")
# or in memory:
# flavor = arrolio.Flavor(layout_spec=..., adapter_rules=..., flow_rules=..., name="sample")

layout = arrolio.layout_json(xml, flavor)
pdf = arrolio.render_pdf(xml, flavor, conformance="pdfa4")
svgs = arrolio.render_svg_pages(xml, flavor)

with arrolio.Pipeline(
    flavor,
    metadata=arrolio.Metadata(title="Sample", lang="en"),
) as pipeline:
    layout = pipeline.layout_json(xml)
    pdf = pipeline.render_pdf(xml)
    pdfs = pipeline.render_pdf_many([xml1, xml2, xml3], workers=4)
```

Batch calls (`layout_many`, `render_many`, and `Pipeline.layout_json_many` /
`Pipeline.render_pdf_many`) run every document through one loaded pipeline on
a thread pool of `workers` threads (default: one per CPU — ctypes releases
the GIL for the engine call). Results come back in input order and are
byte-identical to the single-document calls; a failing document raises
`BatchItemError` with its `index` in the input and the engine error as
`cause`. `scripts/benchmark_parallel.py` measures the scaling.

Entry points: `layout_json`, `pps_json`, `diagnostics_json`,
`content_json`, `render_pdf`, `render_svg_pages`, `render_html`,
`render_epub`, `layout_many`, `render_many`, `validate_json`,
`detect_dialect`, `format_model_language`, `compile_css`, `engine_version`,
`layout_stream_events`, `layout_stream_pdf`, `render_fo_pdf`,
`render_fo_pdf_report`, `xslt_transform`, `render_xslt_pdf`,
`render_xslt_pdf_report`, `idml_frame_json`, `idml_frame_export`,
`idml_frame_pdf`, `idml_frame_roundtrip`.

Wave-2 bindings: `arrolio.layout_stream_events` / `layout_stream_pdf` drive
the `arrolio.layout_stream` v1 FlowEvent/PageEvent JSON Lines protocol;
`arrolio.render_fo_pdf` / `render_fo_pdf_report` compile XSL-FO 1.1 directly
to PDF in pure Rust with `base_dir`, `font_dirs`, `font_paths`, `profile`,
`icc_profile_path`, `output_condition`, `metadata_date` and
`emit_layout_stream` options; `arrolio.idml_frame_json` /
`idml_frame_export` / `idml_frame_pdf` / `idml_frame_roundtrip` map IDML
packages to and from the typed frame document model and render through frame
layout; `arrolio.xslt_transform` runs an XSLT 1.0 stylesheet with moxml/leptris
(Java-free `xalan:`/Metanorma helper shim, top-level `params`) and
`arrolio.render_xslt_pdf` / `render_xslt_pdf_report` chain the transform into
the pure-Rust XSL-FO -> PDF pipeline with the same options as `render_fo_pdf`.

2027 conformance surface: `ConformanceProfile` / `conformance_profiles()` enumerate
the PDF/A-4, PDF/UA-2 and WTPDF profiles accepted by `conformance=`;
`Diagnostic` / `DiagnosticsReport` provide typed diagnostics;
`extract_manifest()` and `verify_provenance()` read and verify the embedded
C2PA-style `arrolio-provenance.json` manifest (manifest id + OpenSSL
signature when the `openssl` CLI is available); `ProvenanceError` is the
typed failure for missing/malformed manifests. `scripts/golden_corpus.py`
replays the shared cross-runtime corpus against the committed golden
manifest when `ARROLIO_CROSS_RUNTIME_DIR` points at the corpus checkout.

Types: `Flavor` (in-memory layout specification, or a flavor directory
path accepted anywhere a `Flavor` is), `Metadata` (document metadata),
`Pipeline` (a loaded flavor reused across calls, context manager),
`ArrolioError`, `BatchItemError` (a batch call failed on one document:
`index` + `cause`).

Keyword options on every entry point and `Pipeline`: `input_path`,
`extra_image_dirs`, `logo_path`, `strict`, `max_passes`, `metadata`,
`conformance` (`pdfa4`, `pdfa4f`, `pdfa4e`, `pdfua2`, `wtpdf1r`,
`wtpdf1a`).

License: BSD-2-Clause.
